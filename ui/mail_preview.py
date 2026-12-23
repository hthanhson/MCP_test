"""ui://ilvg/mail-preview.html — Interactive Mail Review, Edit, Select & Send Confirmation."""

from .shared import build_mcp_app_html

_CSS = """
.mp-card-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  flex-wrap: wrap;
  margin-bottom: 8px;
}
.mp-meta { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.mp-to { font-size: 12.5px; color: var(--text); margin-bottom: 6px; }
.mp-summary { font-size: 12px; color: var(--text-muted); margin-bottom: 8px; }
.mp-body { min-height: 112px; line-height: 1.5; white-space: pre-wrap; }
.mp-locked { opacity: 0.85; }
.chk { width: 15px; height: 15px; cursor: pointer; accent-color: var(--accent); }
.chk:disabled { cursor: not-allowed; }
.mp-inline-err { font-size: 11.5px; color: var(--err-fg); font-weight: 600; margin-top: 4px; }
"""

_BODY = """
<div class="header">
  <div>
    <h1 class="header-title" id="mp-title">Mail chờ gửi cho requester</h1>
    <p class="header-sub" id="mp-sub">Kiểm tra, sửa tiêu đề hoặc nội dung mail nếu cần rồi xác nhận gửi.</p>
  </div>
  <div class="header-actions">
    <button type="button" class="btn btn-sm" id="btn-display-mode" onclick="ILVGMcpApp.toggleDisplayMode()">Toàn màn hình</button>
  </div>
</div>

<div id="mp-cards"><div class="empty">Chưa có mail nào chờ gửi.</div></div>

<div class="footer-bar">
  <span class="footer-meta" id="mp-counter">Đã chọn 0/0 mail</span>
  <div class="btn-row">
    <button type="button" class="btn" id="mp-cancel">Chưa gửi</button>
    <button type="button" class="btn btn-primary" id="mp-send" disabled>Gửi mail đã chọn</button>
  </div>
</div>
"""

_JS = r"""
(function () {
  const { esc, sdpTicketUrl, openLink, sendMessage, updateModelContext, setErrors, showToast } = window.ILVGMcpApp;
  let state = {
    title: "Mail chờ gửi cho requester",
    sdpBaseUrl: "",
    systemError: "",
    mails: [],
    selected: new Set(),
    drafts: {},
    submitted: false,
    sending: false,
  };

  function normCode(raw) {
    return String(raw || "").trim().replace(/^#+/, "");
  }

  function hasEmail(m) {
    return Boolean(String(m.requesterEmail || "").trim());
  }

  function getDraft(code) {
    return state.drafts[code] || { subject: "", body: "", origSubject: "", origBody: "" };
  }

  function canSelect(m) {
    const code = normCode(m.ticketCode);
    const d = getDraft(code);
    return !state.submitted && !state.sending && hasEmail(m) && Boolean(String(d.body || "").trim());
  }

  function updateFooter() {
    const total = state.mails.length;
    const validSelected = state.mails.filter((m) => {
      const c = normCode(m.ticketCode);
      const d = getDraft(c);
      return state.selected.has(c) && hasEmail(m) && Boolean(String(d.body || "").trim());
    });
    document.getElementById("mp-counter").textContent = state.submitted
      ? `Đã gửi yêu cầu cho ${validSelected.length}/${total} mail`
      : `Đã chọn ${validSelected.length}/${total} mail`;
    document.getElementById("mp-send").disabled = state.submitted || state.sending || validSelected.length === 0;
    document.getElementById("mp-cancel").disabled = state.submitted || state.sending;
  }

  function render() {
    document.getElementById("mp-title").textContent = state.title || "Mail chờ gửi cho requester";
    setErrors(state.systemError ? [state.systemError] : []);
    const wrap = document.getElementById("mp-cards");

    if (!state.mails.length) {
      wrap.innerHTML = `<div class="empty">${state.systemError ? "Chưa tải được danh sách mail. Rê chuột vào biểu tượng cảnh báo góc trên phải để xem chi tiết lỗi." : "Chưa có mail nào chờ gửi."}</div>`;
      updateFooter();
      return;
    }

    wrap.innerHTML = state.mails.map((m, idx) => {
      const code = normCode(m.ticketCode);
      const d = getDraft(code);
      const emailOk = hasEmail(m);
      const bodyOk = Boolean(String(d.body || "").trim());
      const selectable = canSelect(m);
      const isChecked = state.selected.has(code) && emailOk && bodyOk;
      const url = sdpTicketUrl(m.ticketId, state.sdpBaseUrl);
      const edited = d.subject !== d.origSubject || d.body !== d.origBody;
      const notes = Array.isArray(m.notes) ? m.notes.filter(Boolean) : [];
      const toText = emailOk
        ? `${esc(m.requesterName || "")}${m.requesterName ? " " : ""}(${esc(m.requesterEmail)})`
        : "Chưa có email requester";

      return `<div class="card ${!emailOk ? "mp-locked" : ""}" data-card="${idx}">
        <div class="mp-card-head">
          <div class="mp-meta">
            <input type="checkbox" class="chk mp-chk" data-code="${esc(code)}" ${isChecked ? "checked" : ""} ${selectable ? "" : "disabled"} />
            <strong>Ticket</strong>
            ${url
              ? `<button type="button" class="link-btn mp-open" data-url="${esc(url)}">#${esc(code)}</button>`
              : `<strong>#${esc(code)}</strong>`}
            ${m.templateName ? `<span class="badge badge-info">${esc(m.templateName)}</span>` : ""}
            ${edited ? `<span class="badge badge-warn">Đã sửa</span>` : ""}
          </div>
          ${!emailOk ? `<span class="badge badge-err">Chưa có email requester</span>` : ""}
        </div>

        <div class="mp-to"><strong>Tới:</strong> <span class="${emailOk ? "" : "muted"}">${toText}</span></div>
        ${m.requestSummary ? `<div class="mp-summary"><strong>Yêu cầu:</strong> ${esc(m.requestSummary)}</div>` : ""}
        ${notes.length ? `<div class="banner banner-warn" style="margin-bottom:8px">${notes.map((n) => `<div>• ${esc(n)}</div>`).join("")}</div>` : ""}

        <div class="field" style="margin-bottom:8px">
          <label for="mp-subj-${idx}">Tiêu đề (để trống thì flow tự đặt Re: ...)</label>
          <input type="text" id="mp-subj-${idx}" class="input mp-subj" data-code="${esc(code)}" value="${esc(d.subject)}" placeholder="Để trống nếu muốn flow tự đặt tiêu đề" ${state.submitted || state.sending ? "disabled" : ""} />
        </div>

        <div class="field">
          <label for="mp-body-${idx}">Nội dung mail</label>
          <textarea id="mp-body-${idx}" class="textarea mp-body" data-code="${esc(code)}" ${state.submitted || state.sending ? "disabled" : ""}>${esc(d.body)}</textarea>
          ${!bodyOk ? `<div class="mp-inline-err">Nội dung mail đang trống — không thể gửi mail này.</div>` : ""}
        </div>
      </div>`;
    }).join("");

    wrap.querySelectorAll(".mp-open").forEach((el) => {
      el.addEventListener("click", () => openLink(el.getAttribute("data-url")));
    });
    wrap.querySelectorAll(".mp-chk").forEach((el) => {
      el.addEventListener("change", (ev) => {
        const c = ev.target.getAttribute("data-code");
        if (ev.target.checked) state.selected.add(c);
        else state.selected.delete(c);
        updateFooter();
      });
    });
    wrap.querySelectorAll(".mp-subj").forEach((el) => {
      el.addEventListener("input", (ev) => {
        const c = ev.target.getAttribute("data-code");
        if (!state.drafts[c]) return;
        state.drafts[c].subject = ev.target.value;
        const card = ev.target.closest(".card");
        if (card) {
          const edited = state.drafts[c].subject !== state.drafts[c].origSubject || state.drafts[c].body !== state.drafts[c].origBody;
          let badge = card.querySelector(".mp-edited-badge");
          const meta = card.querySelector(".mp-meta");
          if (edited && !badge && meta) {
            meta.insertAdjacentHTML("beforeend", `<span class="badge badge-warn mp-edited-badge">Đã sửa</span>`);
          } else if (!edited && badge) {
            badge.remove();
          }
        }
      });
    });
    wrap.querySelectorAll(".mp-body").forEach((el) => {
      el.addEventListener("input", (ev) => {
        const c = ev.target.getAttribute("data-code");
        if (!state.drafts[c]) return;
        const wasOk = Boolean(String(state.drafts[c].body || "").trim());
        state.drafts[c].body = ev.target.value;
        const isOk = Boolean(String(ev.target.value || "").trim());
        const card = ev.target.closest(".card");
        const chk = card && card.querySelector(".mp-chk");
        if (!isOk) {
          state.selected.delete(c);
          if (chk) { chk.checked = false; chk.disabled = true; }
          if (card && !card.querySelector(".mp-inline-err")) {
            ev.target.insertAdjacentHTML("afterend", `<div class="mp-inline-err">Nội dung mail đang trống — không thể gửi mail này.</div>`);
          }
        } else if (!wasOk && isOk) {
          const mailObj = state.mails.find((m) => normCode(m.ticketCode) === c);
          if (chk && mailObj && hasEmail(mailObj) && !state.submitted && !state.sending) {
            chk.disabled = false;
          }
          const errEl = card && card.querySelector(".mp-inline-err");
          if (errEl) errEl.remove();
        }
        if (card) {
          const edited = state.drafts[c].subject !== state.drafts[c].origSubject || state.drafts[c].body !== state.drafts[c].origBody;
          const badge = card.querySelector(".mp-edited-badge");
          const meta = card.querySelector(".mp-meta");
          if (edited && !badge && meta) {
            meta.insertAdjacentHTML("beforeend", `<span class="badge badge-warn mp-edited-badge">Đã sửa</span>`);
          } else if (!edited && badge) {
            badge.remove();
          }
        }
        updateFooter();
      });
    });

    updateFooter();
  }

  function applyData(data) {
    if (!data || typeof data !== "object") return;
    if (data.title) state.title = String(data.title);
    if (data.sdpBaseUrl) state.sdpBaseUrl = String(data.sdpBaseUrl);
    if (data.systemError !== undefined) state.systemError = String(data.systemError || "");
    if (Array.isArray(data.mails)) {
      state.mails = data.mails;
      state.selected = new Set();
      state.drafts = {};
      state.submitted = false;
      state.sending = false;
      data.mails.forEach((m) => {
        const c = normCode(m.ticketCode);
        const subj = String(m.subject || "");
        const body = String(m.body || "");
        state.drafts[c] = { subject: subj, body, origSubject: subj, origBody: body };
        if (hasEmail(m) && body.trim()) state.selected.add(c);
      });
    }
    render();
  }

  document.getElementById("mp-send").addEventListener("click", async () => {
    if (state.submitted || state.sending) return;
    const chosen = state.mails
      .map((m) => {
        const c = normCode(m.ticketCode);
        const d = getDraft(c);
        return { mail: m, code: c, draft: d };
      })
      .filter(({ mail, code, draft }) => state.selected.has(code) && hasEmail(mail) && Boolean(String(draft.body || "").trim()));
    if (!chosen.length) return;

    state.sending = true;
    render();

    const codeList = chosen.map((x) => "#" + x.code).join(", ");
    const msgParts = [`Đồng ý gửi mail cho: ${codeList}.`];
    const ctxMails = chosen.map(({ code, draft }) => {
      const edited = draft.subject !== draft.origSubject || draft.body !== draft.origBody;
      if (edited) {
        const subjLabel = String(draft.subject || "").trim() || "để trống";
        msgParts.push(`Nội dung đã sửa của #${code} (tiêu đề: ${subjLabel}):\n<<<\n${draft.body}\n>>>`);
      }
      return { ticketCode: code, subject: draft.subject, body: draft.body, edited };
    });

    await updateModelContext(
      `Technician đã xác nhận gửi ${chosen.length} mail: ${codeList}`,
      { confirmed: true, action: "gui_mail", mails: ctxMails }
    );
    const ok = await sendMessage(msgParts.join("\n"));
    state.sending = false;
    if (ok) {
      state.submitted = true;
      showToast(`Đã gửi xác nhận gửi ${chosen.length} mail.`);
    }
    render();
  });

  document.getElementById("mp-cancel").addEventListener("click", async () => {
    if (state.submitted || state.sending) return;
    state.sending = true;
    render();
    const ok = await sendMessage("Chưa gửi mail nào, mình muốn xem lại.");
    state.sending = false;
    if (ok) state.submitted = true;
    render();
  });

  window.ILVGMcpApp.init({
    appName: "ilvg-mail-preview",
    onToolInput: (args) => { if (args && typeof args === "object") applyData(args); },
    onToolResult: (data) => applyData(data),
  });
})();
"""


def render_mail_preview() -> str:
    return build_mcp_app_html("Mail chờ gửi cho requester", _BODY, _CSS, _JS)
