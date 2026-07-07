import { BaseStep } from "./BaseStep.js";
import { api, appendMsg } from "./api.js";

/**
 * Step 2 – RAG Document Q&A
 * API: POST /api/rag/ingest, POST /api/rag/ask, GET /api/rag/status, GET /api/rag/inspect
 */
export class RagStep extends BaseStep {
  constructor(meta) {
    super(meta);
    this.k = 3;
    this.messagesEl = null;
    this.sourcesEl = null;
    this.indexBadge = null;
  }

  createPanel() {
    const el = document.createElement("div");
    el.className = "panel hidden";
    el.id = "panel-rag";
    el.innerHTML = `
      <div class="rag-status-bar">
        <span class="index-badge">جاري التحقق من الفهرس...</span>
      </div>
      <div class="messages"></div>
      <div class="sources-box hidden">
        <strong>المصادر:</strong>
        <ul class="sources-list"></ul>
        <details class="context-details">
          <summary>معاينة السياق المسترجع</summary>
          <pre class="context-preview"></pre>
        </details>
      </div>
      <form class="input-row rag-form">
        <input type="text" placeholder="اسأل عن مستندات Acme..." autocomplete="off" />
        <button type="submit">بحث</button>
      </form>
    `;

    this.messagesEl = el.querySelector(".messages");
    this.sourcesEl = el.querySelector(".sources-box");
    this.indexBadge = el.querySelector(".index-badge");

    el.querySelector(".rag-form").addEventListener("submit", (e) => {
      e.preventDefault();
      const input = el.querySelector("input");
      const q = input.value.trim();
      input.value = "";
      if (q) this.ask(q);
    });

    return el;
  }

  renderControls(container) {
    container.innerHTML = "";

    const ingestBtn = document.createElement("button");
    ingestBtn.className = "primary";
    ingestBtn.textContent = "فهرسة المستندات";
    ingestBtn.onclick = () => this.ingest();
    container.appendChild(ingestBtn);

    const inspectBtn = document.createElement("button");
    inspectBtn.textContent = "عرض الفهرس";
    inspectBtn.onclick = () => this.inspect();
    container.appendChild(inspectBtn);

    const kWrap = document.createElement("div");
    kWrap.className = "control-group";
    kWrap.innerHTML = `
      <label>عدد النتائج (k): <strong class="k-val">${this.k}</strong></label>
      <input type="range" min="1" max="8" step="1" value="${this.k}" />
    `;
    kWrap.querySelector("input").oninput = (e) => {
      this.k = parseInt(e.target.value, 10);
      kWrap.querySelector(".k-val").textContent = this.k;
    };
    container.appendChild(kWrap);

    const prompts = document.createElement("div");
    prompts.className = "try-prompts-inline";
    (this.meta.try_prompts || []).forEach((p) => {
      const chip = document.createElement("button");
      chip.type = "button";
      chip.className = "prompt-chip";
      chip.textContent = p;
      chip.onclick = () => this.ask(p);
      prompts.appendChild(chip);
    });
    container.appendChild(prompts);
  }

  async onSelect() {
    await this.refreshStatus();
  }

  async refreshStatus() {
    try {
      const data = await api("/api/rag/status");
      if (data.indexed) {
        this.indexBadge.textContent = `✓ ${data.chunks} chunks مفهرسة`;
        this.indexBadge.className = "index-badge ready";
      } else {
        this.indexBadge.textContent = "⚠ لم تُفهرس بعد — اضغط فهرسة المستندات";
        this.indexBadge.className = "index-badge warn";
      }
    } catch {
      this.indexBadge.textContent = "خطأ في الاتصال";
    }
  }

  async ingest() {
    appendMsg(this.messagesEl, "system", "جاري فهرسة المستندات...");
    try {
      const data = await api("/api/rag/ingest", { method: "POST", body: "{}" });
      appendMsg(
        this.messagesEl,
        "system",
        `تمت الفهرسة: ${data.chunks} chunks من ${data.sources.join(", ")}`
      );
      await this.refreshStatus();
    } catch (e) {
      appendMsg(this.messagesEl, "system", `خطأ: ${e.message}`);
    }
  }

  async inspect() {
    try {
      const data = await api("/api/rag/inspect");
      appendMsg(this.messagesEl, "system", `الفهرس: ${data.total} chunks في ${data.collection}`);
      data.chunks.slice(0, 5).forEach((c, i) => {
        appendMsg(this.messagesEl, "system", `${i + 1}. [${c.source}] ${c.preview}...`);
      });
      if (data.total > 5) {
        appendMsg(this.messagesEl, "system", `... و ${data.total - 5} chunks أخرى`);
      }
    } catch (e) {
      appendMsg(this.messagesEl, "system", `خطأ: ${e.message}`);
    }
  }

  async ask(question) {
    if (this.loading) return;
    this.loading = true;
    appendMsg(this.messagesEl, "user", question);

    try {
      const data = await api("/api/rag/ask", {
        method: "POST",
        body: JSON.stringify({ question, k: this.k }),
      });
      appendMsg(this.messagesEl, "bot", data.answer);

      const list = this.sourcesEl.querySelector(".sources-list");
      list.innerHTML = "";
      data.sources.forEach((s) => {
        const li = document.createElement("li");
        li.textContent = s;
        list.appendChild(li);
      });
      this.sourcesEl.querySelector(".context-preview").textContent = data.context_preview;
      this.sourcesEl.classList.remove("hidden");
    } catch (e) {
      appendMsg(this.messagesEl, "system", `خطأ: ${e.message}`);
    } finally {
      this.loading = false;
    }
  }
}
