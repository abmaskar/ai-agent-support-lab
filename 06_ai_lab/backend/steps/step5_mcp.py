"""Step 5 – MCP Protocol (from 05_mcp) — HTTP mirror for web UI + Cursor config."""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter

from backend.base import BaseStep
from config.settings import PROJECT_ROOT
from shared import rag as rag_utils

LAB_ROOT = Path(__file__).resolve().parents[2]
STAGE3_ROOT = LAB_ROOT.parent
VENV_PYTHON = PROJECT_ROOT / ".venv" / "bin" / "python"
MCP_SERVER = STAGE3_ROOT / "05_mcp" / "server.py"

DOCS_PATH = PROJECT_ROOT / "data" / "documents"
COLLECTION = "ai_lab_mcp"


class McpStep(BaseStep):
    id = "mcp"
    step = 5
    status = "ready"
    title = "MCP Protocol"
    title_ar = "بروتوكول MCP"
    icon = "🔌"
    project = "05_mcp"
    concept = "Tools exposed via stdio to Cursor (HTTP mirror in AI Lab)"
    learn = (
        "MCP = بروتوكول قياسي يربط Cursor بأدواتك. هنا نعرض نفس الأدوات عبر HTTP "
        "للتعلم، ونسخ الإعداد لربط Cursor الحقيقي."
    )
    controls = [
        {"id": "show_config", "type": "button", "label": "نسخ إعداد Cursor"},
        {"id": "test_all", "type": "button", "label": "اختبار كل الأدوات"},
    ]
    try_prompts = [
        "list_plans",
        "refund_policy annual",
        "search_policy pro rate limit",
    ]

    TOOL_DEFINITIONS = [
        {
            "name": "search_policy",
            "description": "Search Acme SaaS company documents (policies, API, pricing)",
            "params": [{"name": "query", "type": "string", "required": True}],
        },
        {
            "name": "list_plans",
            "description": "Return Acme SaaS pricing plans summary",
            "params": [],
        },
        {
            "name": "refund_policy",
            "description": "Check refund policy for annual or monthly plan",
            "params": [{"name": "plan_type", "type": "string", "required": True}],
        },
    ]

    def __init__(self) -> None:
        self._vectorstore = None

    def _get_store(self):
        if self._vectorstore is None:
            try:
                self._vectorstore = rag_utils.load_vectorstore(COLLECTION)
            except FileNotFoundError:
                self._vectorstore = rag_utils.build_vectorstore(
                    DOCS_PATH, COLLECTION, reset=True
                )
        return self._vectorstore

    def get_cursor_config(self) -> dict:
        return {
            "mcpServers": {
                "acme-support": {
                    "command": str(VENV_PYTHON.resolve()),
                    "args": [str(MCP_SERVER.resolve())],
                }
            }
        }

    def list_tools(self) -> dict:
        return {
            "tools": self.TOOL_DEFINITIONS,
            "note": (
                "In Cursor, the AI picks tools automatically. "
                "Here you call them manually to learn how MCP tools work."
            ),
            "server_script": str(MCP_SERVER.resolve()),
        }

    def search_policy(self, query: str) -> str:
        vs = self._get_store()
        context, docs = rag_utils.retrieve_context(vs, query, k=3)
        sources = [Path(d.metadata.get("source", "")).name for d in docs]
        return f"Sources: {', '.join(sources)}\n\n{context}"

    def list_plans(self) -> str:
        return (
            "Starter: $29/mo – 5 users, email support\n"
            "Pro: $79/mo – 25 users, API, priority support\n"
            "Enterprise: custom – SSO, Saudi residency"
        )

    def refund_policy(self, plan_type: str) -> str:
        if plan_type.lower() == "annual":
            return "Annual plans: full refund within 14 days of purchase."
        if plan_type.lower() == "monthly":
            return "Monthly plans: non-refundable."
        return "Specify plan_type as 'annual' or 'monthly'."

    def call_tool(self, name: str, args: dict | None = None) -> dict:
        args = args or {}
        handlers = {
            "search_policy": lambda: self.search_policy(args.get("query", "")),
            "list_plans": lambda: self.list_plans(),
            "refund_policy": lambda: self.refund_policy(args.get("plan_type", "")),
        }
        if name not in handlers:
            return {"error": f"Unknown tool: {name}", "result": None}
        if name == "search_policy" and not args.get("query"):
            return {"error": "query required", "result": None}
        if name == "refund_policy" and not args.get("plan_type"):
            return {"error": "plan_type required (annual or monthly)", "result": None}

        result = handlers[name]()
        return {"tool": name, "args": args, "result": result}

    def test_all_tools(self) -> list[dict]:
        return [
            self.call_tool("list_plans"),
            self.call_tool("refund_policy", {"plan_type": "annual"}),
            self.call_tool("search_policy", {"query": "pro rate limit"}),
        ]

    def register_routes(self, router: APIRouter) -> None:
        step = self

        @router.get("/mcp/tools")
        def mcp_tools():
            return step.list_tools()

        @router.get("/mcp/config")
        def mcp_config():
            return step.get_cursor_config()

        @router.post("/mcp/call")
        def mcp_call(body: dict):
            return step.call_tool(body.get("tool", ""), body.get("args"))

        @router.post("/mcp/test-all")
        def mcp_test_all():
            return {"results": step.test_all_tools()}
