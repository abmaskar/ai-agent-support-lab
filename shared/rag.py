"""Shared RAG helpers for Stage 3 projects."""

from __future__ import annotations

from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from config.settings import PROJECT_ROOT, settings

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
CHUNK_SIZE = 500
CHUNK_OVERLAP = 50


def get_embeddings() -> HuggingFaceEmbeddings:
    return HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)


def load_documents(path: Path) -> list[Document]:
    """Load .txt or .pdf files from a file or directory."""
    path = Path(path)
    docs: list[Document] = []

    if path.is_file():
        files = [path]
    else:
        files = sorted(path.glob("**/*"))

    for f in files:
        if f.suffix.lower() == ".txt":
            docs.extend(TextLoader(str(f), encoding="utf-8").load())
        elif f.suffix.lower() == ".pdf":
            docs.extend(PyPDFLoader(str(f)).load())

    return docs


def chunk_documents(documents: list[Document]) -> list[Document]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
    )
    return splitter.split_documents(documents)


def get_chroma_path(collection: str) -> Path:
    base = PROJECT_ROOT / settings.chroma_persist_dir
    return base / collection


def build_vectorstore(
    source_path: Path,
    collection_name: str,
    *,
    reset: bool = False,
) -> Chroma:
    persist = str(get_chroma_path(collection_name))
    embeddings = get_embeddings()

    if reset:
        import shutil

        p = Path(persist)
        if p.exists():
            shutil.rmtree(p)

    raw = load_documents(source_path)
    if not raw:
        raise FileNotFoundError(f"No .txt or .pdf files found in {source_path}")

    chunks = chunk_documents(raw)
    return Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        collection_name=collection_name,
        persist_directory=persist,
    )


def load_vectorstore(collection_name: str) -> Chroma:
    persist = str(get_chroma_path(collection_name))
    if not Path(persist).exists():
        raise FileNotFoundError(
            f"Collection '{collection_name}' not found. Run ingest first."
        )
    return Chroma(
        collection_name=collection_name,
        embedding_function=get_embeddings(),
        persist_directory=persist,
    )


def retrieve_context(
    vectorstore: Chroma,
    query: str,
    k: int = 3,
) -> tuple[str, list[Document]]:
    docs = vectorstore.similarity_search(query, k=k)
    context = "\n\n---\n\n".join(d.page_content for d in docs)
    return context, docs
