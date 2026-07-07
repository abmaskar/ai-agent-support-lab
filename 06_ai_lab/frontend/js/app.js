import { api } from "./api.js";
import { BaseStep } from "./BaseStep.js";
import { ChatStep } from "./ChatStep.js";
import { RagStep } from "./RagStep.js";
import { AgentStep } from "./AgentStep.js";
import { SupportStep } from "./SupportStep.js";
import { McpStep } from "./McpStep.js";

const STEP_CLASSES = {
  chat: ChatStep,
  rag: RagStep,
  agent: AgentStep,
  support: SupportStep,
  mcp: McpStep,
};

class App {
  constructor() {
    this.features = [];
    this.steps = {};
    this.activeId = "chat";
    this.navEl = document.getElementById("feature-nav");
    this.workspaceEl = document.getElementById("workspace");
    this.controlsEl = document.getElementById("controls");
  }

  async init() {
    const health = await api("/api/health");
    const { features } = await api("/api/features");
    this.features = features;

    for (const meta of features) {
      const StepClass = STEP_CLASSES[meta.id] || BaseStep;
      const instance = new StepClass(meta);
      this.steps[meta.id] = instance;
      instance.mount(this.workspaceEl);
    }

    this.renderNav();
    this.selectFeature("chat");
    console.log(`AI Lab ready — Step ${health.step}`);
  }

  renderNav() {
    this.navEl.innerHTML = "";
    this.features.forEach((f) => {
      const btn = document.createElement("button");
      btn.className = `nav-item${f.id === this.activeId ? " active" : ""}`;
      btn.innerHTML = `
        <span class="icon">${f.icon}</span>
        <span class="meta">
          ${f.title_ar}
          <small>Step ${f.step} · ${f.project}</small>
        </span>
        <span class="status-dot ${f.status === "ready" ? "ready" : "soon"}"></span>
      `;
      btn.onclick = () => this.selectFeature(f.id);
      this.navEl.appendChild(btn);
    });
  }

  selectFeature(id) {
    this.activeId = id;
    const meta = this.features.find((f) => f.id === id);
    if (!meta) return;

    document.getElementById("feature-icon").textContent = meta.icon;
    document.getElementById("feature-title").textContent = `${meta.title_ar} — ${meta.title}`;
    document.getElementById("feature-concept").textContent = meta.concept;
    document.getElementById("feature-learn").textContent = meta.learn;

    const badge = document.getElementById("feature-status");
    badge.textContent = meta.status === "ready" ? "جاهز" : `Step ${meta.step}`;
    badge.className = `badge ${meta.status === "ready" ? "ready" : "soon"}`;

    Object.values(this.steps).forEach((s) => s.hide());
    const step = this.steps[id];
    step.show();
    step.renderControls(this.controlsEl, this);
    step.onSelect?.(this);

    this.renderNav();
  }
}

const app = new App();
app.init().catch((e) => {
  document.body.innerHTML = `<pre style="color:red;padding:2rem">فشل التحميل: ${e.message}\n\nتأكد من: python run.py</pre>`;
});
