"""Step 2 – RAG Document Q&A (from 02_pdf_assistant)."""

from __future__ import annotations

from pathlib import Path
from typing import TypedDict

from fastapi import APIRouter
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph

from backend.base import BaseStep
from config.langchain_llm import get_chat_model
from config.settings import PROJECT_ROOT
from shared import rag as rag_utils

DOCS_PATH = PROJECT_ROOT / "data" / "documents"
COLLECTION = "ai_lab_rag"

SYSTEM = (
    "You are a document assistant. Answer ONLY from the provided context. "
    "Read bullet lists carefully: each line is a separate plan (Starter, Pro, Enterprise). "
    "Do NOT copy values from one plan to another. "
    "If the answer is not in the context, say 'لا توجد معلومات في المستندات'. "
    "Be concise. Answer in the same language as the question."
)


class RAGState(TypedDict):
    question: str
    context: str
    sources: list[str]
    answer: str
    k: int


class RagStep(BaseStep):
    id = "rag"
    step = 2
    status = "ready"
    title = "RAG – Document Q&A"
    title_ar = "بحث في المستندات"
    icon = "📄"
    project = "02_pdf_assistant"
    concept = "Embeddings + Chroma + Retrieval"
    learn = (
        "بدل أن يعتمد النموذج على ذاكرته، نبحث في مستنداتك ونحقن النتائج "
        "في الـ prompt. الإجابة مبنية على مصادر حقيقية."
    )
    controls = [
        {"id": "ingest", "type": "button", "label": "فهرسة المستندات"},
        {"id": "inspect", "type": "button", "label": "عرض الفهرس"},
        {"id": "k", "type": "slider", "label": "عدد النتائج (k)", "min": 1, "max": 8, "step": 1, "default": 3},
    ]
    try_prompts = [
        "What is the Pro plan rate limit?",
        "سياسة الاسترجاع للخطة السنوية",
        "How many users on Starter plan?",
    ]

    def __init__(self) -> None:
        self._vectorstore = None
        self._graph = None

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

        def retrieve(state: RAGState) -> dict:
            vs = step._get_store()
            k = state.get("k") or 3
            context, docs = rag_utils.retrieve_context(vs, state["question"], k=k)
            sources = [d.metadata.get("source", "?") for d in docs]
            return {"context": context, "sources": sources}

        def generate(state: RAGState) -> dict:
            llm = get_chat_model(temperature=0)
            messages = [
                SystemMessage(content=SYSTEM),
                HumanMessage(
                    content=f"Context:\n{state['context']}\n\nQuestion: {state['question']}"
                ),
            ]
            response = llm.invoke(messages)
            return {"answer": response.content}

        builder = StateGraph(RAGState)
        builder.add_node("retrieve", retrieve)
        builder.add_node("generate", generate)
        builder.add_edge(START, "retrieve")
        builder.add_edge("retrieve", "generate")
        builder.add_edge("generate", END)
        self._graph = builder.compile()

    def ingest(self, *, reset: bool = True) -> dict:
        self._vectorstore = rag_utils.build_vectorstore(DOCS_PATH, COLLECTION, reset=reset)
        count = self._vectorstore._collection.count()
        source_files = sorted(
            f.name for f in DOCS_PATH.glob("**/*") if f.suffix.lower() in (".txt", ".pdf")
        )
        return {
            "collection": COLLECTION,
            "chunks": count,
            "path": str(rag_utils.get_chroma_path(COLLECTION)),
            "sources": source_files,
        }

    def status_info(self) -> dict:
        persist = rag_utils.get_chroma_path(COLLECTION)
        if not persist.exists():
            return {"indexed": False, "chunks": 0, "path": str(persist)}

        vs = self._get_store()
        return {
            "indexed": True,
            "chunks": vs._collection.count(),
            "path": str(persist),
            "docs_path": str(DOCS_PATH),
        }

    def inspect(self) -> dict:
        vs = self._get_store()
        data = vs._collection.get(include=["documents", "metadatas"])
        chunks = []
        documents = data.get("documents") or []
        metadatas = data.get("metadatas") or []
        for doc, meta in zip(documents, metadatas):
            source = str(meta.get("source", "?"))
            chunks.append({
                "source": Path(source).name,
                "chars": len(doc),
                "preview": doc[:120].replace("\n", " "),
            })
        return {"collection": COLLECTION, "total": len(chunks), "chunks": chunks}

    def ask(self, question: str, *, k: int = 3) -> dict:
        self._ensure_graph()
        if self._graph is None:
            raise RuntimeError("RAG graph is not initialized.")
        result = self._graph.invoke({
            "question": question,
            "context": "",
            "sources": [],
            "answer": "",
            "k": k,
        })
        source_names = [Path(s).name for s in result["sources"]]
        return {
            "question": question,
            "answer": result["answer"],
            "sources": source_names,
            "context_preview": result["context"][:800],
            "k": k,
        }

    def register_routes(self, router: APIRouter) -> None:
        step = self

        @router.post("/rag/ingest")
        def rag_ingest(body: dict | None = None):
            body = body or {}
            return step.ingest(reset=body.get("reset", True))

        @router.get("/rag/status")
        def rag_status():
            return step.status_info()

        @router.get("/rag/inspect")
        def rag_inspect():
            return step.inspect()

        @router.post("/rag/ask")
        def rag_ask(body: dict):
            return step.ask(
                question=body["question"],
                k=int(body.get("k", 3)),
            )
