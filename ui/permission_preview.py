"""ui://ilvg/permission-preview.html — QTNS Permission Grant Preview & Explicit Confirmation."""

from .shared import build_mcp_app_html

_CSS = """
.tk-meta { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
.opts-bar {
  display: flex;
  gap: 14px;
  align-items: center;
  flex-wrap: wrap;
  padding-top: 8px;
  margin-top: 8px;
  border-top: 1px dashed var(--border);
  font-size: 12px;
}
.conf-wrap { display: flex; align-items: center; gap: 6px; }
.chk { width: 15px; height: 15px; cursor: pointer; accent-color: var(--accent); }
"""

_BODY = """
<div class="header">
  <div>
    <h1 class="header-title">Xem trước phân quyền QTNS UAT</h1>
    <p class="header-sub">Kiểm tra kết quả thẩm định, chỉnh số phút work log / tùy chọn gửi mail rồi xác nhận thực hiện.</p>
  </div>
  <div class="header-actions">
    <button type="button" class="btn btn-sm" id="btn-display-mode" onclick="ILVGMcpApp.toggleDisplayMode()">Toàn màn hình</button>
  </div>
</div>

<div id="pp-cards"><div class="empty">Đang chờ bản xem trước phân quyền...</div></div>

<div class="field">
  <label for="pp-note">Ghi chú bổ sung cho agent (tùy chọn)</label>
  <input type="text" id="pp-note" class="input" placeholder="Ví dụ: giữ nguyên kế hoạch, không gửi mail cho ticket #901299..." />
</div>

<div class="footer-bar">
  <span class="footer-meta" id="pp-summary">0 ticket được chọn</span>
  <div class="btn-row">
    <button type="button" class="btn" id="pp-cancel">Hủy / Yêu cầu sửa</button>
    <button type="button" class="btn btn-primary" id="pp-confirm" disabled>Xác nhận thực hiện</button>
  </div>
</div>
"""

_JS = r"""
(function () {
  const { esc, normTicketCode, sdpTicketUrl, openLink, sendMessage, updateModelContext, setErrors, setupQuickMailScreen } = window.ILVGMcpApp;
  const quickMail = setupQuickMailScreen();
  const DECISION_META = {
    SE_GAN: { label: "Sẽ gán", cls: "badge-ok" },
    KHONG_CAN_CAP: { label: "Không cần cấp", cls: "badge-info" },
    CAN_BO_SUNG: { label: "Chưa đủ phê duyệt", cls: "badge-warn" },
    CAN_BAN_XEM: { label: "Cần bạn xem", cls: "badge-err" },
    LOI: { label: "Lỗi", cls: "badge-err" },
  };
  const APPROVAL_META = {
    DAT: { label: "Đạt", cls: "badge-ok" },
    DAT_MOT_PHAN: { label: "Đạt một phần", cls: "badge-warn" },
    KHONG_DAT: { label: "Không đạt", cls: "badge-err" },
  };

  let state = { tickets: [], mailTargets: [], sdpBaseUrl: "", systemError: "", included: new Set(), worklogs: {}, sendEmails: {}, submitted: false, sending: false };

  function syncMailTargets() {
    if (Array.isArray(state.mailTargets) && state.mailTargets.length) {
      quickMail.setTargets(state.mailTargets);
      return;
    }
    const list = state.tickets
      .map((tk) => ({ ticketCode: normTicketCode(tk.ticketCode) }))
      .filter((t) => Boolean(t.ticketCode));
    quickMail.setTargets(list);
  }

  function syncErrorIcon() {
    const errs = [];
    if (state.systemError) errs.push(state.systemError);
    state.tickets.forEach((tk) => {
      if (tk.decision === "LOI") {
        const firstReason = (Array.isArray(tk.items) && tk.items[0] && tk.items[0].reason) || "Có lỗi xử lý.";
        errs.push(`Ticket #${tk.ticketCode || "?"}: ${firstReason}`);
      }
    });
    setErrors(errs);
  }

  function render() {
    syncErrorIcon();
    const wrap = document.getElementById("pp-cards");
    if (!state.tickets.length) {
      wrap.innerHTML = `<div class="empty">${state.systemError ? "Không tải được dữ liệu phân quyền. Rê chuột vào biểu tượng cảnh báo góc trên phải để xem chi tiết lỗi." : "Chưa có ticket phân quyền nào để xem trước."}</div>`;
      document.getElementById("pp-confirm").disabled = true;
      document.getElementById("pp-summary").textContent = "0 ticket được chọn";
      return;
    }

    wrap.innerHTML = state.tickets.map((tk) => {
      const code = String(tk.ticketCode || "");
      const meta = DECISION_META[tk.decision] || { label: tk.decision || "-", cls: "badge-neutral" };
      const isInc = state.included.has(code);
      const url = sdpTicketUrl(tk.ticketId, state.sdpBaseUrl);
      const items = Array.isArray(tk.items) ? tk.items : [];
      const mins = state.worklogs[code] !== undefined ? state.worklogs[code] : (tk.worklogMinutes ?? 10);
      const sendMail = state.sendEmails[code] !== undefined ? state.sendEmails[code] : (tk.sendEmail !== false);
      const canEditPlan = tk.decision === "SE_GAN" || tk.decision === "KHONG_CAN_CAP" || tk.decision === "CAN_BO_SUNG";
      const warnings = [];
      items.forEach((it) => {
        if (it.isLowTrust || (typeof it.confidence === "number" && it.confidence < 85)) {
          warnings.push(`Độ tin cậy thấp (${it.confidence ?? "?"}%): ${it.reason || "kiểm tra lại phiếu phê duyệt"}.`);
        }
        if (Array.isArray(it.notes)) it.notes.forEach((n) => warnings.push(n));
      });

      return `<div class="card">
        <div class="card-head">
          <div class="tk-meta">
            <input type="checkbox" class="chk pp-inc" data-code="${esc(code)}" ${isInc ? "checked" : ""} />
            <strong>Ticket</strong>
            ${url
              ? `<button type="button" class="link-btn pp-open" data-url="${esc(url)}">#${esc(code)}</button>`
              : `<strong>#${esc(code)}</strong>`}
            <span class="badge ${meta.cls}">${esc(meta.label)}</span>
          </div>
          <span class="muted" style="font-size:11.5px">${items.length} nhân viên / mục</span>
        </div>

        ${warnings.length ? `<div class="banner banner-warn" style="margin-bottom:8px">${warnings.map((w) => `<div>• ${esc(w)}</div>`).join("")}</div>` : ""}

        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Nhân viên</th>
                <th>Quyền &amp; Phạm vi</th>
                <th>Phê duyệt</th>
                <th>Kế hoạch</th>
              </tr>
            </thead>
            <tbody>
              ${items.map((it) => {
                const am = APPROVAL_META[it.approvalResult] || { label: it.approvalResult || "-", cls: "badge-neutral" };
                const conf = typeof it.confidence === "number" ? Math.max(0, Math.min(100, it.confidence)) : null;
                const meterCls = conf !== null && conf < 70 ? "err" : (conf !== null && conf < 85 ? "warn" : "");
                const planText = Array.isArray(it.plan) ? it.plan.join(" · ") : (it.plan || "-");
                return `<tr>
                  <td>
                    <div><strong>${esc(it.employeeName || "-")}</strong> ${it.employeeId ? `<span class="mono muted">(${esc(it.employeeId)})</span>` : ""}</div>
                    <div class="muted" style="font-size:11.5px">${esc([it.title, it.company].filter(Boolean).join(" · "))}</div>
                    ${it.email ? `<div class="muted mono" style="font-size:11px">${esc(it.email)}</div>` : ""}
                  </td>
                  <td>
                    <div><strong>${esc(it.roleName || "-")}</strong></div>
                    <div class="muted" style="font-size:11.5px">${esc(it.orgName || "-")}</div>
                  </td>
                  <td>
                    <div style="display:flex;gap:5px;align-items:center;flex-wrap:wrap">
                      <span class="badge ${am.cls}">${esc(am.label)}</span>
                      ${it.approverName ? `<span style="font-size:12px">${esc(it.approverName)}${it.approverLevel ? " (" + esc(it.approverLevel) + ")" : ""}</span>` : ""}
                    </div>
                    ${conf !== null ? `<div class="conf-wrap" style="margin-top:4px"><div class="meter ${meterCls}"><span style="width:${conf}%"></span></div><span class="mono muted">${conf}%</span></div>` : ""}
                    ${it.reason ? `<div class="muted" style="font-size:11.5px;margin-top:3px">${esc(it.reason)}</div>` : ""}
                    ${it.suggestedApprover ? `<div style="font-size:11.5px;margin-top:2px;color:var(--warn-fg)">Nên xin duyệt: ${esc(it.suggestedApprover)}</div>` : ""}
                  </td>
                  <td style="font-size:12px">${esc(planText)}</td>
                </tr>`;
              }).join("")}
            </tbody>
          </table>
        </div>

        ${canEditPlan ? `<div class="opts-bar">
          ${tk.decision !== "CAN_BO_SUNG" ? `<label style="display:flex;align-items:center;gap:6px">
            Work log (phút):
            <input type="number" min="0" max="480" step="5" class="input input-sm pp-mins" data-code="${esc(code)}" value="${esc(mins)}" style="width:68px" />
          </label>` : `<span class="muted">Không ghi work log / không resolve</span>`}
          <label style="display:flex;align-items:center;gap:6px;cursor:pointer">
            <input type="checkbox" class="chk pp-mail" data-code="${esc(code)}" ${sendMail ? "checked" : ""} />
            Gửi mail requester
          </label>
        </div>` : ""}
      </div>`;
    }).join("");

    const incCount = state.included.size;
    document.getElementById("pp-summary").textContent = state.submitted
      ? `Đã gửi xác nhận cho ${incCount}/${state.tickets.length} ticket`
      : `Đã chọn xác nhận ${incCount}/${state.tickets.length} ticket`;
    document.getElementById("pp-confirm").disabled = incCount === 0 || state.submitted || state.sending;
    document.getElementById("pp-cancel").disabled = state.submitted || state.sending;

    wrap.querySelectorAll(".pp-inc").forEach((el) => {
      el.addEventListener("change", (ev) => {
        const c = ev.target.getAttribute("data-code");
        if (ev.target.checked) state.included.add(c);
        else state.included.delete(c);
        render();
      });
    });
    wrap.querySelectorAll(".pp-mins").forEach((el) => {
      el.addEventListener("change", (ev) => {
        state.worklogs[ev.target.getAttribute("data-code")] = Number(ev.target.value) || 0;
      });
    });
    wrap.querySelectorAll(".pp-mail").forEach((el) => {
      el.addEventListener("change", (ev) => {
        state.sendEmails[ev.target.getAttribute("data-code")] = Boolean(ev.target.checked);
      });
    });
    wrap.querySelectorAll(".pp-open").forEach((el) => {
      el.addEventListener("click", () => openLink(el.getAttribute("data-url")));
    });
  }

  function applyData(data) {
    if (!data || typeof data !== "object") return;
    if (data.systemError !== undefined) state.systemError = String(data.systemError || "");
    if (data.sdpBaseUrl) state.sdpBaseUrl = data.sdpBaseUrl;
    if (Array.isArray(data.mailTargets)) state.mailTargets = data.mailTargets;
    if (Array.isArray(data.tickets)) {
      state.tickets = data.tickets;
      state.submitted = false;
      state.sending = false;
      state.included = new Set();
      state.worklogs = {};
      state.sendEmails = {};
      data.tickets.forEach((tk) => {
        const code = String(tk.ticketCode || "");
        if (tk.decision === "SE_GAN" || tk.decision === "KHONG_CAN_CAP" || tk.decision === "CAN_BO_SUNG") {
          state.included.add(code);
        }
        state.worklogs[code] = tk.worklogMinutes ?? (tk.decision === "CAN_BO_SUNG" ? 0 : 10);
        state.sendEmails[code] = tk.sendEmail !== false;
      });
    }
    syncMailTargets();
    render();
  }

  document.getElementById("pp-confirm").addEventListener("click", async () => {
    if (state.submitted || state.sending) return;
    const selectedTickets = state.tickets
      .filter((t) => state.included.has(String(t.ticketCode || "")))
      .map((t) => {
        const c = String(t.ticketCode || "");
        return {
          ticketCode: c,
          decision: t.decision,
          worklogMinutes: state.worklogs[c] ?? 10,
          sendEmail: state.sendEmails[c] !== false,
        };
      });
    if (!selectedTickets.length) return;
    state.sending = true;
    render();
    const note = document.getElementById("pp-note").value.trim();
    const lines = selectedTickets.map((t) => {
      const mailTxt = t.sendEmail ? "gửi mail" : "không gửi mail";
      const wlTxt = t.decision === "CAN_BO_SUNG" ? "On Hold" : `work log ${t.worklogMinutes} phút`;
      return `#${t.ticketCode} (${wlTxt}, ${mailTxt})`;
    });
    await updateModelContext(
      `Technician đã xác nhận thực hiện phân quyền cho: ${lines.join("; ")}`,
      { confirmed: true, tickets: selectedTickets, note }
    );
    const ok = await sendMessage(
      `Đồng ý thực hiện kế hoạch phân quyền cho: ${lines.join(", ")}.` + (note ? ` Ghi chú: ${note}` : "")
    );
    state.sending = false;
    if (ok) state.submitted = true;
    syncMailTargets();
    render();
  });

  document.getElementById("pp-cancel").addEventListener("click", async () => {
    if (state.submitted || state.sending) return;
    state.sending = true;
    render();
    const note = document.getElementById("pp-note").value.trim();
    const ok = await sendMessage(note ? `Chưa thực hiện, cần sửa: ${note}` : "Hủy kế hoạch này, mình muốn chỉnh lại.");
    state.sending = false;
    if (ok) state.submitted = true;
    syncMailTargets();
    render();
  });

  window.ILVGMcpApp.init({
    appName: "ilvg-permission-preview",
    onToolInput: (args) => { if (args && typeof args === "object") applyData(args); },
    onToolResult: (data) => applyData(data),
  });
})();
"""


def render_permission_preview() -> str:
    return build_mcp_app_html("Xem trước phân quyền QTNS", _BODY, _CSS, _JS, enable_quick_mail=True)
