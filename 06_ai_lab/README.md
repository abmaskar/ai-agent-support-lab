# Project 6 – AI Lab (تطبيق Stage 3 الموحّد)

كل خطوة = **class واحدة** في Backend و Frontend.

## التشغيل

```bash
cd stage3-applications/06_ai_lab
source ../../.venv/bin/activate
python run.py
```

## كل الخطوات جاهزة

| Step | Backend | Frontend | API |
|------|---------|----------|-----|
| 1 Chat | `step1_chat.py` | `ChatStep.js` | `/api/chat` |
| 2 RAG | `step2_rag.py` | `RagStep.js` | `/api/rag/*` |
| 3 Agent | `step3_agent.py` | `AgentStep.js` | `/api/agent/*` |
| 4 Support | `step4_support.py` | `SupportStep.js` | `/api/support/*` |
| 5 MCP | `step5_mcp.py` | `McpStep.js` | `/api/mcp/*` |

## الهيكل

```
backend/steps/          ← class لكل step
frontend/js/            ← class لكل step
backend/registry.py     ← يربط الكل بالـ API
```

## متطلبات

- `OLLAMA_MODEL` — Chat, RAG, Support
- `OLLAMA_TOOL_MODEL=llama3.2:1b` — Agent (Step 3)

```bash
ollama pull qwen2:0.5b
ollama pull llama3.2:1b
```

## MCP في Cursor

من تبويب MCP → **نسخ إعداد Cursor** → الصق في Settings → MCP

أو شغّل `python ../05_mcp/server.py` للوضع الحقيقي (stdio).

