/**
 * Base class for every AI Lab step (frontend).
 * Each step owns its panel, controls, and API calls.
 */
export class BaseStep {
  constructor(meta) {
    this.meta = meta;
    this.panel = null;
    this.loading = false;
  }

  get id() {
    return this.meta.id;
  }

  get isReady() {
    return this.meta.status === "ready";
  }

  /** Build the workspace panel DOM (override in subclass). */
  createPanel() {
    const el = document.createElement("div");
    el.className = "panel hidden";
    el.id = `panel-${this.id}`;
    el.innerHTML = `
      <div class="coming-soon">
        <h3>قريباً — Step ${this.meta.step}</h3>
        <p>راجع <code>backend/steps/step${this.meta.step}_${this.id}.py</code></p>
        <ul class="try-prompts"></ul>
      </div>
    `;
    const list = el.querySelector(".try-prompts");
    (this.meta.try_prompts || []).forEach((p) => {
      const li = document.createElement("li");
      li.textContent = `جرّب لاحقاً: ${p}`;
      list.appendChild(li);
    });
    return el;
  }

  /** Render control buttons/sliders in the learn panel (override in subclass). */
  renderControls(container, app) {
    // default: no extra controls for coming_soon steps
  }

  mount(workspace) {
    this.panel = this.createPanel();
    workspace.appendChild(this.panel);
  }

  show() {
    this.panel?.classList.remove("hidden");
    this.panel?.classList.add("active");
  }

  hide() {
    this.panel?.classList.add("hidden");
    this.panel?.classList.remove("active");
  }

  onSelect(app) {
    // called when user picks this step in sidebar
  }
}
