"""Step 4 – Structured Output (from 04_support_bot)."""

from __future__ import annotations

import json
import re
from enum import Enum
from pathlib import Path
from typing import Any, TypedDict

from fastapi import APIRouter
from langchain_core.messages import SystemMessage
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

from backend.base import BaseStep
from config.langchain_llm import get_chat_model
from config.settings import PROJECT_ROOT
from shared import rag as rag_utils

DOCS_PATH = PROJECT_ROOT / "data" / "documents"
COLLECTION = "ai_lab_support"


class TicketCategory(str, Enum):
    BILLING = "billing"
    TECHNICAL = "technical"
    FEATURE = "feature"
    OTHER = "other"


class TicketPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class SupportTicket(BaseModel):
    category: TicketCategory
    priority: TicketPriority
    confidence: float = Field(ge=0, le=1)
    answer: str
    needs_human: bool
    source_files: list[str] = Field(default_factory=list)


class SupportState(TypedDict):
    message: str
    context: str
    sources: list[str]
    ticket: dict


def _fix_category(val: Any) -> str:
    text = str(val).lower()
    for cat in ("billing", "technical", "feature", "other"):
        if cat in text:
            return cat
    return "other"


def _fix_priority(val: Any) -> str:
    text = str(val).lower()
    for p in ("high", "medium", "low"):
        if p in text:
            return p
    return "medium"


def _fix_source_files(val: Any, fallback: list[str]) -> list[str]:
    if not val:
        return fallback
    if isinstance(val, list):
        names = []
        for item in val:
            if isinstance(item, str):
                names.append(Path(item).name)
            elif isinstance(item, dict):
                path = item.get("file_path") or item.get("path") or ""
                names.append(Path(str(path)).name)
        return names or fallback
    return fallback


def parse_structured(raw: str, sources: list[str]) -> SupportTicket:
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)

    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        try:
            data = json.loads(match.group())
            data["category"] = _fix_category(data.get("category", "other"))
            data["priority"] = _fix_priority(data.get("priority", "medium"))
            data["source_files"] = _fix_source_files(data.get("source_files"), sources)
            if "answer" not in data or not str(data["answer"]).strip():
                data["answer"] = "Unable to generate answer."
            return SupportTicket.model_validate(data)
        except (json.JSONDecodeError, ValueError):
            pass

    ans_match = re.search(r'"answer"\s*:\s*"((?:[^"\\]|\\.)*)"', text, re.DOTALL)
    answer = ans_match.group(1) if ans_match else text[:500]

    return SupportTicket(
        category=TicketCategory.OTHER,
        priority=TicketPriority.MEDIUM,
        confidence=0.5,
        answer=answer,
        needs_human=True,
        source_files=sources,
    )


class SupportStep(BaseStep):
    id = "support"
    step = 4
    status = "ready"
    title = "Structured Output"
    title_ar = "مخرجات منظمة"
    icon = "🎫"
    project = "04_support_bot"
    concept = "RAG + Pydantic JSON schema"
    learn = (
        "بدل نص حر، النموذج يرجع JSON ثابت: category, priority, confidence, needs_human. "
        "مفيد للأتمتة وقواعد البيانات."
    )
    controls = [
        {"id": "ingest", "type": "button", "label": "فهرسة مستندات الدعم"},
    ]
    try_prompts = [
        "I want a refund on my annual plan",
        "API rate limit on Pro",
        "How do I get an API token?",
    ]

    def __init__(self) -> None:
        self._graph = None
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

    def _ensure_graph(self):
        if self._graph is not None:
            return
        step = self

        def retrieve(state: SupportState) -> dict:
            vs = step._get_store()
            context, docs = rag_utils.retrieve_context(vs, state["message"], k=3)
            sources = [Path(d.metadata.get("source", "")).name for d in docs]
            return {"context": context, "sources": sources}

        def analyze_and_reply(state: SupportState) -> dict:
            llm = get_chat_model(temperature=0)
            example = json.dumps({
                "category": "billing",
                "priority": "medium",
                "confidence": 0.9,
                "answer": "Annual plans are refundable within 14 days.",
                "needs_human": False,
                "source_files": ["refund_policy.txt"],
            })
            prompt = f"""You are Acme SaaS support. Use ONLY the context below.

Context:
{state['context']}

Customer message:
{state['message']}

Return ONLY valid JSON (no markdown). Example:
{example}

Rules:
- category: ONE of billing, technical, feature, other
- source_files: list of filename strings only
- answer: short helpful reply in customer's language
- needs_human: true if angry or context has no answer
"""
            response = llm.invoke([SystemMessage(content=prompt)])
            ticket = parse_structured(response.content or "", state["sources"])
            return {"ticket": ticket.model_dump(mode="json")}

        builder = StateGraph(SupportState)
        builder.add_node("retrieve", retrieve)
        builder.add_node("analyze", analyze_and_reply)
        builder.add_edge(START, "retrieve")
        builder.add_edge("retrieve", "analyze")
        builder.add_edge("analyze", END)
        self._graph = builder.compile()

    def ingest(self, *, reset: bool = True) -> dict:
        self._vectorstore = rag_utils.build_vectorstore(DOCS_PATH, COLLECTION, reset=reset)
        return {
            "collection": COLLECTION,
            "chunks": self._vectorstore._collection.count(),
            "path": str(rag_utils.get_chroma_path(COLLECTION)),
        }

    def greeting_ticket(self) -> dict:
        return SupportTicket(
            category=TicketCategory.OTHER,
            priority=TicketPriority.LOW,
            confidence=1.0,
            answer=(
                "Hello! I'm Acme SaaS support. I can help with billing, refunds, API, and plans. "
                "What do you need?"
            ),
            needs_human=False,
            source_files=[],
        ).model_dump(mode="json")

    def ask(self, message: str) -> dict:
        low = message.strip().lower()
        if low in ("hi", "hello", "hey", "مرحبا", "السلام عليكم"):
            return {"ticket": self.greeting_ticket(), "greeting": True}

        self._ensure_graph()
        result = self._graph.invoke({
            "message": message,
            "context": "",
            "sources": [],
            "ticket": {},
        })
        return {"ticket": result["ticket"], "greeting": False}

    def register_routes(self, router: APIRouter) -> None:
        step = self

        @router.post("/support/ingest")
        def support_ingest(body: dict | None = None):
            body = body or {}
            return step.ingest(reset=body.get("reset", True))

        @router.post("/support/ask")
        def support_ask(body: dict):
            return step.ask(message=body["message"])
