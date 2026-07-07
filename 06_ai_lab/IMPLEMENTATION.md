# AI Lab – خطة التنفيذ (من صفر إلى مستخدم نهائي)

تطبيق واحد يجمع كل أنماط Stage 3 مع واجهة تعليمية.

---

## الهدف النهائي

```
المستخدم يفتح المتصفح → يختار ميزة → يقرأ الشرح → يتحكم بالإعدادات → يجرب
```

| الميزة | المصدر | ما يتحكم فيه المستخدم |
|--------|--------|------------------------|
| Chat + Memory | `01_chatbot` | temperature، مسح المحادثة، إحصائيات tokens |
| RAG | `02_pdf_assistant` | ingest، عدد النتائج k، سؤال |
| Agent | `03_coding_assistant` | sandbox files، أوامر مباشرة |
| Structured | `04_support_bot` | سؤال → JSON ticket |
| MCP | `05_mcp` | عرض الأدوات + تعليمات ربط Cursor |

---

## المعمارية

```
┌─────────────────────────────────────────────────────────┐
│  Frontend (HTML/CSS/JS)          localhost:8000         │
│  ├── Sidebar: 5 features + شرح                          │
│  └── Panel: controls + chat/output                      │
└──────────────────────┬──────────────────────────────────┘
                       │ REST API (JSON)
┌──────────────────────▼──────────────────────────────────┐
│  FastAPI Backend                                        │
│  ├── steps/step1_chat.py  → ChatStep                    │
│  ├── steps/step2_rag.py   → RagStep                     │
│  ├── steps/step3_agent.py → AgentStep (skeleton)        │
│  └── registry.py          → يربط كل الـ classes بالـ API │
└──────────────────────┬──────────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────────┐
│  Existing Stage 3 code                                  │
│  config/ · shared/rag.py · shared/tokens.py             │
└─────────────────────────────────────────────────────────┘
```

**لماذا FastAPI + Vanilla JS؟**
- لا build step (npm) — تشغيل بأمر واحد
- مناسب للتعلم: ترى API + UI بوضوح
- كـ Full-Stack: لاحقاً تستبدل الـ frontend بـ React دون تغيير الـ API

---

## خطوات التنفيذ

### ✅ Step 1 – Shell + Chat
- [x] `ChatStep` class (backend + frontend)

### ✅ Step 2 – RAG Panel
- [x] `RagStep` class
- [x] `POST /api/rag/ingest`, `POST /api/rag/ask`, `GET /api/rag/status`, `GET /api/rag/inspect`
- [x] UI: ingest، slider k، مصادر، معاينة السياق

---

### ✅ Step 3 – Agent Panel
- [x] `AgentStep` class
- [x] `POST /api/agent/run`, `GET /api/agent/files`
- [x] UI: tool steps، sandbox files

### ✅ Step 4 – Structured Support Panel
- [x] `SupportStep` class
- [x] `POST /api/support/ingest`, `POST /api/support/ask`
- [x] UI: جدول JSON ticket

### ✅ Step 5 – MCP Panel
- [x] `McpStep` class
- [x] `GET /api/mcp/tools`, `POST /api/mcp/call`, `GET /api/mcp/config`
- [x] UI: قائمة أدوات + استدعاء + نسخ إعداد Cursor

---

### Step 6 – Production (Stage 4 preview)
- [ ] Docker + `docker-compose`
- [ ] Rate limiting
- [ ] Error boundaries في UI
- [ ] (اختياري) نشر على Railway / Fly.io

---

## كيف تبني أي ميزة جديدة (القالب)

```
1. backend/steps/stepN_*.py  ← class + logic + routes
2. frontend/js/*Step.js      ← class + panel + controls
3. سجّل في registry / STEP_CLASSES
```

كل ميزة = **3 ملفات** + **قسم في الواجهة**.

---

## قرارات تقنية

| القرار | الاختيار | السبب |
|--------|----------|-------|
| API | FastAPI | async، OpenAPI docs تلقائية على `/docs` |
| Frontend | Vanilla JS | بسيط للتعلم، لا webpack |
| State | thread_id في localStorage | memory عبر LangGraph checkpointer |
| Vector DB | Chroma (موجود) | collection منفصلة `ai_lab` |
| Models | Ollama من `.env` | نفس إعداد المشاريع السابقة |

---

## التسليم للمستخدم النهائي

| المرحلة | ما يراه المستخدم |
|---------|------------------|
| Step 1 | موقع يعمل + شات + شرح الميزات |
| Step 2–4 | كل الأنماط الخمسة تفاعلية |
| Step 6 | رابط URL عام (deployed) |

**الحد الأدنى للتسليم:** Step 4 (كل الميزات تعمل محلياً).
**التسليم الاحترافي:** Step 6 (Docker + deploy).
