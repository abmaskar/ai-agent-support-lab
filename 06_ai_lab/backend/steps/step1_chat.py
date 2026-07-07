"""Step 1 – Chat + Memory (from 01_chatbot)."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph

from backend.base import BaseStep
from config.langchain_llm import get_chat_model
from config.llm_client import get_model_name, is_local
from shared.tokens import format_stats_line, get_context_window, message_text, usage_stats

SYSTEM_PROMPT = (
    "You are a helpful AI assistant in the AI Lab learning platform. "
    "Be concise. If unsure, say you don't know."
)


class ChatStep(BaseStep):
    id = "chat"
    step = 1
    status = "ready"
    title = "Chat + Memory"
    title_ar = "محادثة + ذاكرة"
    icon = "💬"
    project = "01_chatbot"
    concept = "LangGraph State + MemorySaver"
    learn = (
        "النموذج يتذكر المحادثة عبر thread_id. كل رسالة تُضاف للـ state "
        "ويُعاد إرسال التاريخ للنموذج."
    )
    controls = [
        {"id": "temperature", "type": "slider", "label": "Temperature", "min": 0, "max": 1, "step": 0.1, "default": 0.7},
        {"id": "clear", "type": "button", "label": "محادثة جديدة"},
        {"id": "stats", "type": "button", "label": "إحصائيات Tokens"},
    ]
    try_prompts = ["مرحباً، اسمي عبدالله", "ما اسمي؟", "لخّص ما قلته"]

    def __init__(self) -> None:
        self._graph = None
        self._llm_holder: dict[str, Any] = {}

    def _ensure_graph(self):
        if self._graph is not None:
            return
        self._llm_holder["llm"] = get_chat_model(temperature=0.7)

        def chatbot_node(state: MessagesState) -> dict:
            response = self._llm_holder["llm"].invoke(state["messages"])
            return {"messages": [response]}

        builder = StateGraph(MessagesState)
        builder.add_node("chatbot", chatbot_node)
        builder.add_edge(START, "chatbot")
        builder.add_edge("chatbot", END)
        self._graph = builder.compile(checkpointer=MemorySaver())

    @staticmethod
    def new_thread_id() -> str:
        return str(uuid.uuid4())[:8]

    def chat(
        self,
        message: str,
        thread_id: str,
        *,
        temperature: float = 0.7,
        clear: bool = False,
    ) -> dict:
        self._ensure_graph()
        if clear:
            thread_id = self.new_thread_id()

        self._llm_holder["llm"] = get_chat_model(temperature=temperature)
        config = {"configurable": {"thread_id": thread_id}}

        snap = self._graph.get_state(config)
        seeded = bool(snap.values.get("messages"))

        batch: list = []
        if not seeded:
            batch.append(SystemMessage(content=SYSTEM_PROMPT))
        batch.append(HumanMessage(content=message))

        result = self._graph.invoke({"messages": batch}, config=config)
        last = result["messages"][-1]
        reply = last.content if isinstance(last, AIMessage) else str(last)

        all_messages = list(self._graph.get_state(config).values.get("messages", []))
        stats = usage_stats(all_messages)

        return {
            "thread_id": thread_id,
            "reply": reply,
            "stats": stats,
            "stats_line": format_stats_line(stats),
            "model": get_model_name(),
            "provider": "ollama" if is_local() else "cloud",
            "context_window": get_context_window(get_model_name()),
        }

    def get_thread_stats(self, thread_id: str) -> dict:
        self._ensure_graph()
        config = {"configurable": {"thread_id": thread_id}}
        messages = list(self._graph.get_state(config).values.get("messages", []))
        if not messages:
            return {"thread_id": thread_id, "message_count": 0, "messages": []}

        stats = usage_stats(messages)
        history = [{"role": m.type, "preview": message_text(m)[:120]} for m in messages]
        return {
            "thread_id": thread_id,
            "message_count": len(messages),
            "stats": stats,
            "stats_line": format_stats_line(stats),
            "messages": history,
            "model": get_model_name(),
        }

    def register_routes(self, router: APIRouter) -> None:
        step = self

        @router.post("/chat")
        def post_chat(body: dict):
            return step.chat(
                message=body["message"],
                thread_id=body.get("thread_id") or step.new_thread_id(),
                temperature=float(body.get("temperature", 0.7)),
                clear=bool(body.get("clear", False)),
            )

        @router.get("/chat/stats/{thread_id}")
        def chat_stats(thread_id: str):
            return step.get_thread_stats(thread_id)
