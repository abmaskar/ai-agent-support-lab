"""Step 3 – Agent + Tools (from 03_coding_assistant)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool

from backend.base import BaseStep
from config.langchain_llm import get_chat_model
from config.settings import settings

LAB_ROOT = Path(__file__).resolve().parents[2]
SANDBOX = LAB_ROOT.parent / "03_coding_assistant" / "sandbox"
SANDBOX.mkdir(exist_ok=True)

SYSTEM = """You are a coding assistant with file tools in a sandbox folder.

Rules:
- For greetings (hi, hello): reply briefly and mention you can list/read/search files.
- For file tasks: ALWAYS call the correct tool first (list_files, read_file, search_in_files).
- After a tool returns a result: show that result clearly to the user. Never ignore tool output.
- Never invent file names or file contents. Only report what tools return.
- read_file('hello.py') reads hello.py from sandbox.
- search_in_files('def') searches for the text 'def' inside files.
"""


def _safe_path(relative: str) -> Path:
    target = (SANDBOX / relative).resolve()
    if not str(target).startswith(str(SANDBOX.resolve())):
        raise ValueError("Path outside sandbox")
    return target


@tool
def list_files() -> str:
    """List all files in the coding sandbox directory."""
    files = [f.name for f in SANDBOX.iterdir() if f.is_file()]
    return "\n".join(files) if files else "(empty sandbox)"


@tool
def read_file(filename: str) -> str:
    """Read a file from the sandbox. Example: read_file('hello.py')"""
    path = _safe_path(filename)
    if not path.exists():
        return f"File not found: {filename}"
    return path.read_text(encoding="utf-8")


@tool
def write_file(filename: str, content: str) -> str:
    """Write content to a file in the sandbox."""
    path = _safe_path(filename)
    path.write_text(content, encoding="utf-8")
    return f"Wrote {len(content)} chars to {filename}"


@tool
def search_in_files(keyword: str) -> str:
    """Search for a keyword string inside all sandbox files."""
    matches = []
    for f in SANDBOX.glob("*"):
        if f.is_file() and keyword.lower() in f.read_text(encoding="utf-8").lower():
            matches.append(f.name)
    return "\n".join(matches) if matches else f"No files contain '{keyword}'"


TOOLS = [list_files, read_file, write_file, search_in_files]
TOOL_MAP = {t.name: t for t in TOOLS}


def normalize_tool_args(args: dict) -> dict:
    if "parameters" in args and isinstance(args["parameters"], dict):
        return args["parameters"]
    return {k: v for k, v in args.items() if k not in ("type", "function")}


class AgentStep(BaseStep):
    id = "agent"
    step = 3
    status = "ready"
    title = "Agent + Tools"
    title_ar = "وكيل + أدوات"
    icon = "🔧"
    project = "03_coding_assistant"
    concept = "ReAct loop + tool calling"
    learn = (
        "النموذج يقرر متى يستدعي أداة (قراءة ملف، بحث). حلقة: فكّر → نفّذ → "
        "اقرأ النتيجة → أجب. ستشاهد كل خطوة أداة في الواجهة."
    )
    controls = [
        {"id": "list_files", "type": "button", "label": "عرض ملفات Sandbox"},
    ]
    try_prompts = ["list files", "read hello.py", "search for def"]

    def __init__(self) -> None:
        self._llm = None

    def _get_llm(self):
        if self._llm is None:
            self._llm = get_chat_model(temperature=0, for_tools=True)
            self._llm.bind_tools(TOOLS)
        return self._llm

    def get_model_name(self) -> str:
        if settings.default_provider.value == "ollama":
            return settings.ollama_tool_model
        return settings.openai_model

    def list_sandbox_files(self) -> dict:
        files = [
            {"name": f.name, "size": f.stat().st_size}
            for f in sorted(SANDBOX.iterdir())
            if f.is_file()
        ]
        return {"sandbox": str(SANDBOX), "files": files}

    def run_tool(self, name: str, args: dict) -> str:
        tool_fn = TOOL_MAP.get(name)
        if not tool_fn:
            return f"Unknown tool: {name}"
        clean = normalize_tool_args(args)
        return str(tool_fn.invoke(clean))

    def try_direct_command(self, user_input: str) -> tuple[str | None, list[dict]]:
        """Shortcuts + optional tool step log."""
        text = user_input.strip()
        low = text.lower()
        steps: list[dict] = []

        if low in ("hi", "hello", "hey"):
            return (
                "Hello! I can work with files in the sandbox.\n"
                "Try: list files | read hello.py | search for def",
                steps,
            )

        if low in ("list files", "list files in sandbox", "ls", "dir"):
            result = self.run_tool("list_files", {})
            steps.append({"tool": "list_files", "args": {}, "result": result, "direct": True})
            return result, steps

        if low.startswith("read "):
            args = {"filename": text[5:].strip()}
            result = self.run_tool("read_file", args)
            steps.append({"tool": "read_file", "args": args, "result": result, "direct": True})
            return result, steps

        if low.startswith("search for "):
            args = {"keyword": text[11:].strip()}
            result = self.run_tool("search_in_files", args)
            steps.append({"tool": "search_in_files", "args": args, "result": result, "direct": True})
            return result, steps

        return None, steps

    def agent_loop(self, user_input: str) -> dict:
        direct, steps = self.try_direct_command(user_input)
        if direct is not None:
            return {"answer": direct, "steps": steps, "model": self.get_model_name()}

        llm = self._get_llm()
        messages: list[Any] = [
            SystemMessage(content=SYSTEM),
            HumanMessage(content=user_input),
        ]
        bound = llm.bind_tools(TOOLS)
        last_tool_result: str | None = None

        for _ in range(6):
            response: AIMessage = bound.invoke(messages)
            messages.append(response)

            if not response.tool_calls:
                text = (response.content or "").strip()
                if text and "can't" not in text.lower()[:30]:
                    return {"answer": text, "steps": steps, "model": self.get_model_name()}
                if last_tool_result:
                    return {"answer": last_tool_result, "steps": steps, "model": self.get_model_name()}
                return {"answer": text or "No response.", "steps": steps, "model": self.get_model_name()}

            for call in response.tool_calls:
                clean = normalize_tool_args(call["args"])
                if call["name"] == "read_file" and "filename" not in clean:
                    result = "Error: read_file requires filename. Example: read_file('hello.py')"
                else:
                    result = self.run_tool(call["name"], call["args"])
                last_tool_result = result
                steps.append({
                    "tool": call["name"],
                    "args": call["args"],
                    "result": result[:500],
                    "direct": False,
                })
                messages.append(ToolMessage(content=result, tool_call_id=call["id"]))

        return {
            "answer": last_tool_result or "Too many tool steps.",
            "steps": steps,
            "model": self.get_model_name(),
        }

    def register_routes(self, router: APIRouter) -> None:
        step = self

        @router.get("/agent/files")
        def agent_files():
            return step.list_sandbox_files()

        @router.post("/agent/run")
        def agent_run(body: dict):
            message = body.get("message", "").strip()
            if not message:
                return {"error": "message required"}
            try:
                return step.agent_loop(message)
            except Exception as e:
                err = str(e)
                hint = ""
                if "does not support tools" in err:
                    hint = "Run: ollama pull llama3.2:1b and set OLLAMA_TOOL_MODEL=llama3.2:1b"
                return {"error": err, "hint": hint, "steps": [], "answer": ""}
