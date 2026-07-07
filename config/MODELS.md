# Model Configuration Guide (2026)

## Recommended defaults in this repo

| Use case | Provider | Model | Why |
|----------|----------|-------|-----|
| **Learning (free)** | `ollama` | `qwen2.5:3b` + `llama3.2:3b` | Local, no API cost |
| **Job portfolio demo** | `openai` | `gpt-4o-mini` | Industry standard, cheap, reliable |
| **Agents / coding** | `anthropic` | `claude-sonnet-4-6` | Strong tool use & instruction following |
| **High volume / docs** | `google` | `gemini-2.5-flash` | Low cost, long context |

## Ollama setup

```bash
ollama pull qwen2.5:3b      # chat + RAG (better than qwen2:0.5b)
ollama pull llama3.2:3b     # agents + tools
# minimal fallback:
ollama pull qwen2:0.5b
ollama pull llama3.2:1b
```

## Switch provider

Edit `.env`:

```env
DEFAULT_PROVIDER=openai
OPENAI_MODEL=gpt-4o-mini
```

Then: `python scripts/check_env.py`

## Embeddings note

Stage 3 RAG uses **local HuggingFace** (`all-MiniLM-L6-v2`) in `shared/rag.py`.
`EMBEDDING_*` in `.env` is for future cloud/production use.

## Cost control

- `TEMPERATURE=0` for RAG, support, structured outputs
- `TEMPERATURE=0.7` for chat
- `DAILY_COST_LIMIT_USD=5.00` — wire in Stage 4 monitoring
