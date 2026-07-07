import { BaseStep } from "./BaseStep.js";
import { api, appendMsg } from "./api.js";

/**
 * Step 3 – Agent + Tools
 * API: POST /api/agent/run, GET /api/agent/files
 */
export class AgentStep extends BaseStep {
  constructor(meta) {
    super(meta);
    this.messagesEl = null;
    this.stepsEl = null;
  }

  createPanel() {
    const el = document.createElement("div");
    el.className = "panel hidden";
    el.id = "panel-agent";
    el.innerHTML = `
      <div class="agent-info-bar">
        <span class="model-hint">Model: tool-capable (OLLAMA_TOOL_MODEL)</span>
      </div>
      <div class="messages"></div>
      <div class="tool-steps hidden">
        <strong>خطوات الأدوات:</strong>
        <div class="tool-steps-list"></div>
      </div>
      <form class="input-row agent-form">
        <input type="text" placeholder="list files | read hello.py | search for def" autocomplete="off" />
        <button type="submit">تشغيل الوكيل</button>
      </form>
    `;

    this.messagesEl = el.querySelector(".messages");
    this.stepsEl = el.querySelector(".tool-steps");

    el.querySelector(".agent-form").addEventListener("submit", (e) => {
      e.preventDefault();
      const input = el.querySelector("input");
      const msg = input.value.trim();
      input.value = "";
      if (msg) this.run(msg);
    });

    return el;
  }

  renderControls(container) {
    container.innerHTML = "";

    const listBtn = document.createElement("button");
    listBtn.textContent = "عرض ملفات Sandbox";
    listBtn.onclick = () => this.showFiles();
    container.appendChild(listBtn);

    const prompts = document.createElement("div");
    prompts.className = "try-prompts-inline";
    (this.meta.try_prompts || []).forEach((p) => {
      const chip = document.createElement("button");
      chip.type = "button";
      chip.className = "prompt-chip";
      chip.textContent = p;
      chip.onclick = () => this.run(p);
      prompts.appendChild(chip);
    });
    container.appendChild(prompts);
  }

  renderToolSteps(steps) {
    const list = this.stepsEl.querySelector(".tool-steps-list");
    list.innerHTML = "";
    if (!steps?.length) {
      this.stepsEl.classList.add("hidden");
      return;
    }
    this.stepsEl.classList.remove("hidden");
    steps.forEach((s, i) => {
      const div = document.createElement("div");
      div.className = "tool-step-item";
      const tag = s.direct ? "⚡ مباشر" : "🔧 أداة";
      div.innerHTML = `
        <div class="tool-step-head">${i + 1}. ${tag}: <code>${s.tool}</code></div>
        <div class="tool-step-args">${JSON.stringify(s.args)}</div>
        <pre class="tool-step-result">${s.result}</pre>
      `;
      list.appendChild(div);
    });
  }

  async showFiles() {
    try {
      const data = await api("/api/agent/files");
      if (!data.files.length) {
        appendMsg(this.messagesEl, "system", "Sandbox فارغ");
        return;
      }
      const names = data.files.map((f) => `${f.name} (${f.size}B)`).join(", ");
      appendMsg(this.messagesEl, "system", `Sandbox: ${names}`);
    } catch (e) {
      appendMsg(this.messagesEl, "system", `خطأ: ${e.message}`);
    }
  }

  async run(message) {
    if (this.loading) return;
    this.loading = true;
    appendMsg(this.messagesEl, "user", message);

    try {
      const data = await api("/api/agent/run", {
        method: "POST",
        body: JSON.stringify({ message }),
      });
      if (data.error) {
        appendMsg(this.messagesEl, "system", `خطأ: ${data.error}${data.hint ? " — " + data.hint : ""}`);
        return;
      }
      this.renderToolSteps(data.steps);
      appendMsg(this.messagesEl, "bot", data.answer);
      document.getElementById("model-badge").textContent = data.model || "agent";
    } catch (e) {
      appendMsg(this.messagesEl, "system", `خطأ: ${e.message}`);
    } finally {
      this.loading = false;
    }
  }
}
