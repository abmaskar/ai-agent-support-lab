import { BaseStep } from "./BaseStep.js";
import { api, appendMsg } from "./api.js";

/**
 * Step 1 – Chat + Memory
 * API: POST /api/chat, GET /api/chat/stats/{thread_id}
 */
export class ChatStep extends BaseStep {
  constructor(meta) {
    super(meta);
    this.threadId = localStorage.getItem("ai_lab_thread") || null;
    this.temperature = 0.7;
    this.messagesEl = null;
    this.statsEl = null;
  }

  createPanel() {
    const el = document.createElement("div");
    el.className = "panel hidden";
    el.id = "panel-chat";
    el.innerHTML = `
      <div class="messages"></div>
      <form class="input-row chat-form">
        <input type="text" placeholder="اكتب رسالتك..." autocomplete="off" />
        <button type="submit">إرسال</button>
      </form>
      <p class="stats-line"></p>
    `;
    this.messagesEl = el.querySelector(".messages");
    this.statsEl = el.querySelector(".stats-line");

    el.querySelector(".chat-form").addEventListener("submit", (e) => {
      e.preventDefault();
      const input = el.querySelector("input");
      const msg = input.value.trim();
      input.value = "";
      if (msg) this.send(msg);
    });

    return el;
  }

  renderControls(container, app) {
    container.innerHTML = "";

    const tempWrap = document.createElement("div");
    tempWrap.className = "control-group";
    tempWrap.innerHTML = `
      <label>Temperature: <strong class="temp-val">${this.temperature}</strong></label>
      <input type="range" min="0" max="1" step="0.1" value="${this.temperature}" />
    `;
    tempWrap.querySelector("input").oninput = (e) => {
      this.temperature = parseFloat(e.target.value);
      tempWrap.querySelector(".temp-val").textContent = this.temperature;
    };
    container.appendChild(tempWrap);

    const clearBtn = document.createElement("button");
    clearBtn.textContent = "محادثة جديدة";
    clearBtn.onclick = () => this.clear();
    container.appendChild(clearBtn);

    const statsBtn = document.createElement("button");
    statsBtn.textContent = "إحصائيات Tokens";
    statsBtn.onclick = () => this.showStats();
    container.appendChild(statsBtn);
  }

  onSelect(app) {
    if (this.threadId && this.messagesEl?.childElementCount === 0) {
      appendMsg(this.messagesEl, "system", `متصل — thread: ${this.threadId}`);
    }
  }

  async send(message) {
    if (this.loading) return;
    this.loading = true;
    appendMsg(this.messagesEl, "user", message);

    try {
      const data = await api("/api/chat", {
        method: "POST",
        body: JSON.stringify({
          message,
          thread_id: this.threadId,
          temperature: this.temperature,
        }),
      });
      this.threadId = data.thread_id;
      localStorage.setItem("ai_lab_thread", this.threadId);
      appendMsg(this.messagesEl, "bot", data.reply);
      this.statsEl.textContent = `${data.stats_line} | model: ${data.model}`;
      document.getElementById("model-badge").textContent = data.model;
    } catch (e) {
      appendMsg(this.messagesEl, "system", `خطأ: ${e.message}`);
    } finally {
      this.loading = false;
    }
  }

  async clear() {
    try {
      const data = await api("/api/chat", {
        method: "POST",
        body: JSON.stringify({ message: "hi", clear: true, temperature: this.temperature }),
      });
      this.threadId = data.thread_id;
      localStorage.setItem("ai_lab_thread", this.threadId);
      this.messagesEl.innerHTML = "";
      appendMsg(this.messagesEl, "system", `محادثة جديدة — thread: ${data.thread_id}`);
    } catch (e) {
      appendMsg(this.messagesEl, "system", `خطأ: ${e.message}`);
    }
  }

  async showStats() {
    if (!this.threadId) return;
    try {
      const data = await api(`/api/chat/stats/${this.threadId}`);
      const s = data.stats || {};
      appendMsg(
        this.messagesEl,
        "system",
        `رسائل: ${data.message_count} | مستخدم: ${s.used || 0} tokens | متبقي: ${s.remaining ?? "—"}`
      );
    } catch (e) {
      appendMsg(this.messagesEl, "system", `خطأ: ${e.message}`);
    }
  }
}
