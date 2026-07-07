import { BaseStep } from "./BaseStep.js";
import { api, appendMsg } from "./api.js";

/**
 * Step 4 – Structured Support
 * API: POST /api/support/ingest, POST /api/support/ask
 */
export class SupportStep extends BaseStep {
  constructor(meta) {
    super(meta);
    this.messagesEl = null;
    this.ticketEl = null;
  }

  createPanel() {
    const el = document.createElement("div");
    el.className = "panel hidden";
    el.id = "panel-support";
    el.innerHTML = `
      <div class="messages"></div>
      <div class="ticket-box hidden">
        <table class="ticket-table">
          <thead>
            <tr><th>الحقل</th><th>القيمة</th></tr>
          </thead>
          <tbody></tbody>
        </table>
        <div class="ticket-answer"></div>
      </div>
      <form class="input-row support-form">
        <input type="text" placeholder="رسالة العميل..." autocomplete="off" />
        <button type="submit">تحليل</button>
      </form>
    `;

    this.messagesEl = el.querySelector(".messages");
    this.ticketEl = el.querySelector(".ticket-box");

    el.querySelector(".support-form").addEventListener("submit", (e) => {
      e.preventDefault();
      const input = el.querySelector("input");
      const msg = input.value.trim();
      input.value = "";
      if (msg) this.ask(msg);
    });

    return el;
  }

  renderControls(container) {
    container.innerHTML = "";

    const ingestBtn = document.createElement("button");
    ingestBtn.className = "primary";
    ingestBtn.textContent = "فهرسة مستندات الدعم";
    ingestBtn.onclick = () => this.ingest();
    container.appendChild(ingestBtn);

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

  renderTicket(ticket) {
    const tbody = this.ticketEl.querySelector("tbody");
    tbody.innerHTML = "";
    const fields = ["category", "priority", "confidence", "needs_human"];
    fields.forEach((key) => {
      const tr = document.createElement("tr");
      tr.innerHTML = `<td>${key}</td><td>${ticket[key]}</td>`;
      tbody.appendChild(tr);
    });
    if (ticket.source_files?.length) {
      const tr = document.createElement("tr");
      tr.innerHTML = `<td>source_files</td><td>${ticket.source_files.join(", ")}</td>`;
      tbody.appendChild(tr);
    }
    this.ticketEl.querySelector(".ticket-answer").textContent = ticket.answer;
    this.ticketEl.classList.remove("hidden");
  }

  async ingest() {
    appendMsg(this.messagesEl, "system", "جاري فهرسة مستندات الدعم...");
    try {
      const data = await api("/api/support/ingest", { method: "POST", body: "{}" });
      appendMsg(this.messagesEl, "system", `تمت الفهرسة: ${data.chunks} chunks`);
    } catch (e) {
      appendMsg(this.messagesEl, "system", `خطأ: ${e.message}`);
    }
  }

  async ask(message) {
    if (this.loading) return;
    this.loading = true;
    appendMsg(this.messagesEl, "user", message);

    try {
      const data = await api("/api/support/ask", {
        method: "POST",
        body: JSON.stringify({ message }),
      });
      this.renderTicket(data.ticket);
      appendMsg(this.messagesEl, "bot", data.ticket.answer);
    } catch (e) {
      appendMsg(this.messagesEl, "system", `خطأ: ${e.message}`);
    } finally {
      this.loading = false;
    }
  }
}
