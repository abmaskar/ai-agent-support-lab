# AI Agent Support Lab (Stage 3 Real Project)

Production-oriented AI support assistant lab that combines:
- Chat memory
- RAG over company docs
- Agent + tools loop
- Structured support output
- MCP-compatible tool simulation

## Why this project

This project demonstrates real Applied AI engineering patterns beyond simple chat demos:
- deterministic flows
- class-based modular architecture
- measurable behavior per feature

## Tech

- Python, FastAPI
- LangGraph
- Chroma (vector DB)
- Pydantic
- Ollama/OpenAI via config

## Run

```bash
source .venv/bin/activate
python 06_ai_lab/run.py
```

Open:
- `http://127.0.0.1:8000`
- `http://127.0.0.1:8000/docs`

## Project proof for recruiters

- RAG endpoint: `/api/rag/*`
- Agent endpoint: `/api/agent/*`
- Structured endpoint: `/api/support/*`
- MCP simulation: `/api/mcp/*`

## Screenshots

Put UI screenshots in `screenshots/`.

