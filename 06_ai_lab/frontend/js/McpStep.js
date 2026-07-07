import { BaseStep } from "./BaseStep.js";
import { api, appendMsg } from "./api.js";

/**
 * Step 5 – MCP Protocol
 * API: GET /api/mcp/tools, POST /api/mcp/call, GET /api/mcp/config
 */
export class McpStep extends BaseStep {
  constructor(meta) {
    super(meta);
    this.messagesEl = null;
    this.toolsEl = null;
    this.selectedTool = null;
  }

  createPanel() {
    const el = document.createElement("div");
    el.className = "panel hidden";
    el.id = "panel-mcp";
    el.innerHTML = `
      <div class="mcp-layout">
        <aside class="mcp-tools-sidebar">
          <h4>أدوات MCP</h4>
          <div class="mcp-tools-list"></div>
        </aside>
        <div class="mcp-main">
          <div class="messages"></div>
          <div class="mcp-call-form hidden">
            <div class="mcp-params"></div>
            <button type="button" class="primary mcp-run-btn">استدعاء الأداة</button>
          </div>
        </div>
      </div>
    `;

    this.messagesEl = el.querySelector(".messages");
    this.toolsEl = el.querySelector(".mcp-tools-list");
    this.callForm = el.querySelector(".mcp-call-form");
    this.paramsEl = el.querySelector(".mcp-params");

    el.querySelector(".mcp-run-btn").onclick = () => this.callSelected();

    return el;
  }

  renderControls(container) {
    container.innerHTML = "";

    const configBtn = document.createElement("button");
    configBtn.className = "primary";
    configBtn.textContent = "نسخ إعداد Cursor";
    configBtn.onclick = () => this.copyConfig();
    container.appendChild(configBtn);

    const testBtn = document.createElement("button");
    testBtn.textContent = "اختبار كل الأدوات";
    testBtn.onclick = () => this.testAll();
    container.appendChild(testBtn);

    const prompts = document.createElement("div");
    prompts.className = "try-prompts-inline";
    (this.meta.try_prompts || []).forEach((p) => {
      const chip = document.createElement("button");
      chip.type = "button";
      chip.className = "prompt-chip";
      chip.textContent = p;
      chip.onclick = () => this.runPrompt(p);
      prompts.appendChild(chip);
    });
    container.appendChild(prompts);
  }

  async onSelect() {
    if (this.toolsEl.childElementCount === 0) {
      await this.loadTools();
    }
  }

  async loadTools() {
    try {
      const data = await api("/api/mcp/tools");
      this.toolsEl.innerHTML = "";
      this.tools = data.tools;
      data.tools.forEach((t) => {
        const btn = document.createElement("button");
        btn.className = "mcp-tool-btn";
        btn.innerHTML = `<strong>${t.name}</strong><br><small>${t.description}</small>`;
        btn.onclick = () => this.selectTool(t);
        this.toolsEl.appendChild(btn);
      });
      appendMsg(this.messagesEl, "system", data.note);
    } catch (e) {
      appendMsg(this.messagesEl, "system", `خطأ: ${e.message}`);
    }
  }

  selectTool(tool) {
    this.selectedTool = tool;
    this.callForm.classList.remove("hidden");
    this.paramsEl.innerHTML = "";

    tool.params.forEach((p) => {
      const wrap = document.createElement("div");
      wrap.className = "control-group";
      wrap.innerHTML = `
        <label>${p.name}${p.required ? " *" : ""}</label>
        <input type="text" data-param="${p.name}" placeholder="${p.type}" />
      `;
      this.paramsEl.appendChild(wrap);
    });

    if (!tool.params.length) {
      this.paramsEl.innerHTML = "<em>لا توجد معاملات</em>";
    }
  }

  async callSelected() {
    if (!this.selectedTool) return;
    const args = {};
    this.paramsEl.querySelectorAll("input[data-param]").forEach((inp) => {
      args[inp.dataset.param] = inp.value.trim();
    });

    appendMsg(this.messagesEl, "user", `${this.selectedTool.name}(${JSON.stringify(args)})`);

    try {
      const data = await api("/api/mcp/call", {
        method: "POST",
        body: JSON.stringify({ tool: this.selectedTool.name, args }),
      });
      if (data.error) {
        appendMsg(this.messagesEl, "system", data.error);
        return;
      }
      appendMsg(this.messagesEl, "bot", data.result);
    } catch (e) {
      appendMsg(this.messagesEl, "system", `خطأ: ${e.message}`);
    }
  }

  async runPrompt(prompt) {
    const map = {
      list_plans: { tool: "list_plans", args: {} },
      "refund_policy annual": { tool: "refund_policy", args: { plan_type: "annual" } },
      "search_policy pro rate limit": { tool: "search_policy", args: { query: "pro rate limit" } },
    };
    const call = map[prompt];
    if (!call) return;

    appendMsg(this.messagesEl, "user", prompt);
    try {
      const data = await api("/api/mcp/call", {
        method: "POST",
        body: JSON.stringify(call),
      });
      appendMsg(this.messagesEl, "bot", data.result || data.error);
    } catch (e) {
      appendMsg(this.messagesEl, "system", `خطأ: ${e.message}`);
    }
  }

  async testAll() {
    appendMsg(this.messagesEl, "system", "اختبار كل أدوات MCP...");
    try {
      const data = await api("/api/mcp/test-all", { method: "POST", body: "{}" });
      data.results.forEach((r) => {
        appendMsg(this.messagesEl, "system", `✓ ${r.tool}`);
        appendMsg(this.messagesEl, "bot", r.result);
      });
    } catch (e) {
      appendMsg(this.messagesEl, "system", `خطأ: ${e.message}`);
    }
  }

  async copyConfig() {
    try {
      const config = await api("/api/mcp/config");
      const text = JSON.stringify(config, null, 2);
      await navigator.clipboard.writeText(text);
      appendMsg(this.messagesEl, "system", "تم نسخ إعداد MCP — الصقه في Cursor Settings → MCP");
    } catch (e) {
      appendMsg(this.messagesEl, "system", `خطأ: ${e.message}`);
    }
  }
}
