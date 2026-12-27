"""ui://ilvg/close-ticket.html — Batch & Single Ticket Close (6 columns, Mail popover & Result view)."""

from .shared import build_mcp_app_html

_CSS = """
.ct-table { width: 100%; table-layout: fixed; min-width: 560px; }
.ct-table th, .ct-table td { vertical-align: middle; }
.ct-col-chk { width: 34px; text-align: center; padding-left: 5px; padding-right: 4px; }
.ct-col-code { width: 76px; }
.ct-col-desc { width: auto; min-width: 160px; }
.ct-col-ticket-st { width: 118px; text-align: center; }
.ct-col-proc { width: 180px; }
.ct-col-act { width: 64px; text-align: center; padding-left: 4px; padding-right: 6px; white-space: nowrap; }
.ct-table thead th.ct-col-chk,
.ct-table thead th.ct-col-ticket-st,
.ct-table thead th.ct-col-act { text-align: center; }
.ct-table .chk { vertical-align: middle; margin: 0; }
.chk { width: 15px; height: 15px; cursor: pointer; accent-color: var(--accent); }
.chk:disabled { cursor: not-allowed; }
.subj { font-weight: 600; color: var(--text); word-break: break-word; }
.ct-sub-desc { font-size: 11.5px; color: var(--text-muted); margin-top: 2px; }
.ct-sub-req { font-size: 11px; color: var(--text-muted); margin-top: 2px; }
.st-stack { display: inline-flex; flex-direction: column; align-items: center; gap: 4px; }
.st-detail { font-size: 11px; color: var(--text-muted); text-align: center; word-break: break-word; }
.st-detail.err { color: var(--err-fg); }
.st-detail.warn { color: var(--warn-fg); }
.proc-stack { display: flex; flex-direction: column; align-items: flex-start; gap: 3px; }
.proc-detail { font-size: 11.5px; color: var(--text-muted); word-break: break-word; }
.res-warn { font-size: 11.5px; color: var(--warn-fg); word-break: break-word; }
.row-locked { opacity: 0.84; }
.ct-mail-btn {
  min-width: 32px;
  min-height: 32px;
  width: 32px;
  height: 32px;
}
.ct-mail-btn svg { width: 21px; height: 21px; }
.ct-mail-btn.mail-unsent { color: var(--text-muted); }
.ct-mail-btn.mail-sent { color: var(--ok-fg); }
.ct-mail-btn.mail-err { color: var(--err-fg); }
.ct-mail-btn.mail-unknown { color: var(--warn-fg); }
.ct-mail-btn.mail-pending { color: var(--info-fg); opacity: 0.72; }
.ct-foot-wrap {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding-top: 8px;
  border-top: 1px solid var(--border);
}
.ct-confirm-strip {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  flex-wrap: wrap;
}
.ct-foot-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  flex-wrap: wrap;
}
.ct-foot-bottom {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  flex-wrap: wrap;
}
.ct-mail-opt {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 12.5px;
  cursor: pointer;
}
.ct-mail-opt.disabled { opacity: 0.55; cursor: not-allowed; }
@media (max-width: 719px) {
  .ct-sub-desc, .ct-sub-req { display: none; }
}
"""

_BODY = """
<div class="header">
  <div>
    <h1 class="header-title" id="ct-title">Đóng ticket</h1>
    <p class="header-sub" id="ct-sub">Đang chờ dữ liệu từ agent...</p>
  </div>
  <div class="header-actions">
    <button type="button" class="btn btn-sm" id="btn-display-mode" onclick="ILVGMcpApp.toggleDisplayMode()">Toàn màn hình</button>
  </div>
</div>

<div class="toolbar">
  <input type="search" id="ct-search" class="input input-search" placeholder="Tìm theo mã, tiêu đề, mô tả, người gửi..." />
  <div class="pill-group" id="ct-filters">
    <button type="button" class="pill active" data-filter="all">Tất cả</button>
    <button type="button" class="pill" data-filter="processed">Đã xử lý</button>
    <button type="button" class="pill" data-filter="check">Cần kiểm tra</button>
    <button type="button" class="pill" data-filter="closed">Đã đóng</button>
  </div>
</div>

<div class="table-wrap">
  <table class="ct-table">
    <thead>
      <tr>
        <th class="ct-col-chk"><input type="checkbox" id="ct-select-all" class="chk" title="Chọn tất cả ticket không có cảnh báo (theo bộ lọc hiện tại)" /></th>
        <th class="ct-col-code">Mã</th>
        <th class="ct-col-desc">Tiêu đề &amp; Mô tả</th>
        <th class="ct-col-ticket-st">Trạng thái ticket</th>
        <th class="ct-col-proc">Xử lý</th>
        <th class="ct-col-act">Thao tác</th>
      </tr>
    </thead>
    <tbody id="ct-tbody">
      <tr><td colspan="6" class="empty">Chưa có ticket nào để đóng.</td></tr>
    </tbody>
  </table>
</div>

<div class="ct-foot-wrap">
  <div id="ct-confirm-strip" class="banner banner-warn ct-confirm-strip" style="display:none" role="region" aria-label="Xác nhận đóng ticket có cảnh báo"></div>
  <div class="ct-foot-top" id="ct-mail-row">
    <div class="pager" id="ct-pager" role="navigation" aria-label="Phân trang"></div>
    <label class="ct-mail-opt" id="ct-mail-label">
      <input type="checkbox" class="chk" id="ct-mail-chk" />
      <span id="ct-mail-text">Gửi mail báo requester cho ticket chưa gửi mail (0)</span>
    </label>
  </div>
  <div class="ct-foot-bottom" id="ct-action-row">
    <span class="footer-meta" id="ct-selection-info">Đã chọn 0/10 ticket</span>
    <div class="btn-row" id="ct-btn-row">
      <button type="button" class="btn btn-sm" id="ct-clear" disabled>Bỏ chọn</button>
      <button type="button" class="btn" id="ct-cancel">Chưa đóng</button>
      <button type="button" class="btn btn-primary" id="ct-submit" disabled>Đóng ticket đã chọn (0)</button>
    </div>
  </div>
</div>
"""

_JS = r"""
(function () {
  const {
    esc,
    normTicketCode,
    ICONS,
    DEFAULT_MAIL_BODY,
    renderMailFormHtml,
    bindMailForm,
    sendQuickMail,
    positionOverlay,
    restoreBodyMinHeight,
    renderPager,
    sdpTicketUrl,
    openLink,
    sendMessage,
    updateModelContext,
    showToast,
    setErrors,
  } = window.ILVGMcpApp;

  const PROCESS_META = {
    CHUA_XU_LY: { label: "Chưa xử lý", cls: "badge-neutral" },
    CHO_XAC_NHAN: { label: "Chờ xác nhận", cls: "badge-warn" },
    DA_XU_LY: { label: "Đã xử lý", cls: "badge-ok" },
    CAN_BAN_XEM: { label: "Cần bạn xem", cls: "badge-orange" },
    LOI: { label: "Lỗi", cls: "badge-err" },
  };
  const CLOSE_META = {
    DA_DONG: { label: "Đã đóng", cls: "badge-ok" },
    LOI: { label: "Chưa đóng được", cls: "badge-err" },
    KHONG_RO: { label: "Chưa rõ kết quả", cls: "badge-warn" },
  };

  let state = {
    title: "Đóng ticket",
    sdpBaseUrl: "",
    systemError: "",
    pageSize: 15,
    maxSelect: 10,
    tickets: [],
    selected: new Set(),
    mailDrafts: {},
    sendMail: false,
    filter: "all",
    query: "",
    currentPage: 1,
    confirmWarnOpen: false,
    tempClosing: new Set(),
    tempMailing: new Set(),
    sending: false,
    submitted: false,
  };

  let activeOverlay = null;
  let activeAnchor = null;

  function isClosedRule(t) {
    return t.closeStatus === "DA_DONG" || String(t.status || "").trim().toLowerCase() === "closed";
  }

  function isCanceledStatus(t) {
    const s = String((t && t.status) || "").trim().toLowerCase();
    return s === "canceled" || s === "cancelled";
  }

  function statusBadge(st) {
    const s = String(st || "").toLowerCase();
    if (s === "open") return "badge-info";
    if (s === "in progress") return "badge-warn";
    if (s === "resolved" || s === "closed") return "badge-ok";
    return "badge-neutral";
  }

  function isResultMode() {
    return state.tickets.some((t) => t.closeStatus && t.closeStatus !== "CHO_DONG");
  }

  function isMailEligibleForFooter(t) {
    return t.mailStatus === "CHUA_GUI" || t.mailStatus === "LOI";
  }

  function getMailIconInfo(t) {
    if (state.tempMailing.has(t.code)) {
      return {
        icon: ICONS.mailUnsent,
        cls: "mail-pending",
        tip: "Đang gửi mail",
      };
    }
    if (t.mailStatus === "DA_GUI") {
      return {
        icon: ICONS.mailSent,
        cls: "mail-sent",
        tip: t.mailDetail ? `${t.mailDetail}. Bấm để gửi thêm mail` : "Đã gửi mail. Bấm để gửi thêm mail",
      };
    }
    if (t.mailStatus === "LOI") {
      return {
        icon: ICONS.mailError,
        cls: "mail-err",
        tip: t.mailDetail ? `Chưa gửi được: ${t.mailDetail}. Bấm để soạn lại` : "Chưa gửi được. Bấm để soạn lại",
      };
    }
    if (t.mailStatus === "KHONG_RO") {
      return {
        icon: ICONS.mailUnknown,
        cls: "mail-unknown",
        tip: "Chưa rõ mail đã gửi chưa. Kiểm tra trên ServiceDesk Plus trước khi gửi lại",
      };
    }
    return {
      icon: ICONS.mailUnsent,
      cls: "mail-unsent",
      tip: "Chưa gửi mail trong cuộc chat này. Bấm để soạn mail",
    };
  }

  function getMailNoticeHtml(t) {
    if (t.mailStatus === "DA_GUI") {
      const detail = t.mailDetail ? ` (${esc(t.mailDetail)})` : "";
      return `<div class="banner banner-ok">Ticket này đã gửi mail${detail}. Mail này sẽ gửi thêm.</div>`;
    }
    if (t.mailStatus === "LOI") {
      const detail = t.mailDetail ? `: ${esc(t.mailDetail)}` : "";
      return `<div class="banner banner-err">Lần gửi trước bị lỗi${detail}</div>`;
    }
    if (t.mailStatus === "KHONG_RO") {
      return `<div class="banner banner-warn">Chưa rõ mail trước đã gửi chưa. Kiểm tra Conversations của ticket trước khi gửi.</div>`;
    }
    return "";
  }

  function filtered() {
    const q = state.query.trim().toLowerCase();
    return state.tickets.filter((t) => {
      if (state.filter === "processed") {
        if (t.processStatus !== "DA_XU_LY" || isClosedRule(t)) return false;
      } else if (state.filter === "check") {
        const needCheck = Boolean(t.warning) || t.closeStatus === "LOI" || t.closeStatus === "KHONG_RO";
        if (!needCheck) return false;
      } else if (state.filter === "closed") {
        if (!isClosedRule(t)) return false;
      }
      if (q) {
        const hay = [
          t.code, t.subject, t.description, t.requesterName,
          t.processDetail, t.mailDetail, t.closeDetail,
        ].join(" ").toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }

  function selectedInScreenOrder() {
    return state.tickets.filter((t) => state.selected.has(t.code) && t.selectable);
  }

  function closeActiveOverlay(returnFocus) {
    if (activeOverlay && activeOverlay.parentNode) {
      activeOverlay.parentNode.removeChild(activeOverlay);
    }
    activeOverlay = null;
    restoreBodyMinHeight();
    const anchor = activeAnchor;
    activeAnchor = null;
    if (returnFocus && anchor && typeof anchor.focus === "function") {
      anchor.focus();
    }
  }

  function getOrCreateMailDraft(ticket) {
    const code = ticket.code;
    if (!state.mailDrafts[code]) {
      const hasAgentDraft = Boolean(ticket.mailDraft && String(ticket.mailDraft).trim());
      state.mailDrafts[code] = {
        ccRaw: "",
        subject: "",
        body: hasAgentDraft ? String(ticket.mailDraft) : DEFAULT_MAIL_BODY,
        allowDefaultBody: hasAgentDraft,
        sent: false,
        sending: false,
      };
    }
    return state.mailDrafts[code];
  }

  function openMailPopover(ticket, anchorEl) {
    if (state.submitted || state.sending || state.tempMailing.has(ticket.code) || isCanceledStatus(ticket)) {
      return;
    }
    const wasSame = activeOverlay && activeOverlay.getAttribute("data-code") === ticket.code && activeAnchor === anchorEl;
    closeActiveOverlay(false);
    if (wasSame) return;

    const code = ticket.code;
    const draft = getOrCreateMailDraft(ticket);
    const target = {
      ticketCode: code,
      requesterName: ticket.requesterName || "",
      requesterEmail: ticket.requesterEmail || "",
    };

    const el = document.createElement("div");
    el.className = "ilvg-popover";
    el.setAttribute("role", "dialog");
    el.setAttribute("aria-label", `Gửi mail cho requester ticket #${code}`);
    el.setAttribute("data-code", code);
    el.innerHTML = `
      <div class="pop-head">
        <div>
          <h2 class="pop-title">Gửi mail cho requester</h2>
          <div class="pop-sub">Ticket #${esc(code)}</div>
        </div>
        <button type="button" class="icon-btn" id="pop-close-x" aria-label="Đóng" data-tip="Đóng">${ICONS.closeX}</button>
      </div>
      ${renderMailFormHtml("ctm", target, draft, { noticeHtml: getMailNoticeHtml(ticket) })}
      <div class="pop-foot">
        <button type="button" class="btn btn-sm" id="pop-cancel-btn">Hủy</button>
        <button type="button" class="btn btn-primary btn-sm" id="pop-send-btn" disabled>Gửi mail</button>
      </div>
    `;
    document.body.appendChild(el);
    activeOverlay = el;
    activeAnchor = anchorEl;
    positionOverlay(el, anchorEl);

    const closeBtn = el.querySelector("#pop-close-x");
    const cancelBtn = el.querySelector("#pop-cancel-btn");
    const sendBtn = el.querySelector("#pop-send-btn");

    closeBtn.addEventListener("click", () => closeActiveOverlay(true));
    cancelBtn.addEventListener("click", () => closeActiveOverlay(true));
    bindMailForm("ctm", draft, sendBtn, () => positionOverlay(el, anchorEl));

    sendBtn.addEventListener("click", async () => {
      if (draft.sending || draft.sent || sendBtn.disabled) return;
      draft.sending = true;
      sendBtn.disabled = true;
      cancelBtn.disabled = true;

      const selectedCodes = selectedInScreenOrder().map((t) => t.code);
      const ok = await sendQuickMail(code, draft, {
        source: "ilvg_close_ticket",
        selectedCodes,
        resolutions: [],
      });
      draft.sending = false;
      if (ok) {
        draft.sent = true;
        state.tempMailing.add(code);
        closeActiveOverlay(true);
        showToast("Đã chuyển mail cho agent gửi");
        render();
      } else {
        // Keep popover open with user's draft intact and re-enable buttons
        cancelBtn.disabled = false;
        sendBtn.disabled = false;
      }
    });
  }

  function syncSubtitle() {
    const total = state.tickets.length;
    if (isResultMode()) {
      const closedCount = state.tickets.filter(isClosedRule).length;
      document.getElementById("ct-sub").textContent = `Đã đóng ${closedCount}/${total} ticket`;
      return;
    }
    const processed = state.tickets.filter((t) => t.processStatus === "DA_XU_LY").length;
    const needCheck = state.tickets.filter((t) => Boolean(t.warning)).length;
    document.getElementById("ct-sub").textContent = `${total} ticket · ${processed} đã xử lý · ${needCheck} cần kiểm tra`;
  }

  function renderConfirmStrip() {
    const strip = document.getElementById("ct-confirm-strip");
    if (!state.confirmWarnOpen || state.submitted) {
      strip.style.display = "none";
      strip.innerHTML = "";
      return;
    }
    const chosen = selectedInScreenOrder();
    const warned = chosen.filter((t) => Boolean(t.warning));
    if (!warned.length) {
      state.confirmWarnOpen = false;
      strip.style.display = "none";
      strip.innerHTML = "";
      return;
    }
    const codesTxt = warned.map((t) => "#" + t.code).join(", ");
    strip.style.display = "flex";
    strip.innerHTML = `
      <span><strong>${warned.length} ticket chưa xử lý xong:</strong> ${esc(codesTxt)}. Vẫn đóng?</span>
      <div class="btn-row">
        <button type="button" class="btn btn-sm" id="ct-warn-no">Không</button>
        <button type="button" class="btn btn-primary btn-sm" id="ct-warn-yes">Vẫn đóng ${chosen.length} ticket</button>
      </div>
    `;
    const noBtn = document.getElementById("ct-warn-no");
    const yesBtn = document.getElementById("ct-warn-yes");
    noBtn.addEventListener("click", () => {
      state.confirmWarnOpen = false;
      renderConfirmStrip();
      document.getElementById("ct-submit").focus();
    });
    yesBtn.addEventListener("click", async () => {
      await executeClose();
    });
    noBtn.focus();
  }

  function renderFooter(totalPages) {
    renderPager(document.getElementById("ct-pager"), state.currentPage, totalPages, (p) => {
      closeActiveOverlay(false);
      state.currentPage = p;
      render();
    });

    const anySelectable = state.tickets.some((t) => t.selectable);
    const mailLabel = document.getElementById("ct-mail-label");
    const mailChk = document.getElementById("ct-mail-chk");
    const mailText = document.getElementById("ct-mail-text");
    const btnRow = document.getElementById("ct-btn-row");
    const selInfo = document.getElementById("ct-selection-info");

    if (!anySelectable && state.tickets.length > 0) {
      const closedCount = state.tickets.filter(isClosedRule).length;
      mailLabel.style.display = "none";
      btnRow.style.display = "none";
      selInfo.textContent = `Đã đóng ${closedCount}/${state.tickets.length} ticket`;
      state.confirmWarnOpen = false;
      renderConfirmStrip();
      return;
    }

    mailLabel.style.display = "inline-flex";
    btnRow.style.display = "flex";

    const chosen = selectedInScreenOrder();
    const n = chosen.length;
    const mailEligible = chosen.filter(isMailEligibleForFooter).length;
    if (mailEligible === 0) state.sendMail = false;

    mailText.textContent = `Gửi mail báo requester cho ticket chưa gửi mail (${mailEligible})`;
    const mailDisabled = mailEligible === 0 || state.submitted || state.sending;
    mailChk.checked = state.sendMail && mailEligible > 0;
    mailChk.disabled = mailDisabled;
    mailLabel.classList.toggle("disabled", mailDisabled);

    selInfo.textContent = state.submitted
      ? `Đã chuyển yêu cầu đóng ${n}/${state.maxSelect} ticket`
      : (n > 0
          ? `Đã chọn ${n}/${state.maxSelect} ticket: ${chosen.map((t) => "#" + t.code).join(", ")}`
          : `Đã chọn 0/${state.maxSelect} ticket`);

    const clearBtn = document.getElementById("ct-clear");
    const cancelBtn = document.getElementById("ct-cancel");
    const submitBtn = document.getElementById("ct-submit");
    clearBtn.disabled = n === 0 || state.submitted || state.sending;
    cancelBtn.disabled = state.submitted || state.sending;
    submitBtn.textContent = `Đóng ticket đã chọn (${n})`;
    submitBtn.disabled = n === 0 || state.submitted || state.sending;
    submitBtn.title = "";

    renderConfirmStrip();
  }

  function render() {
    document.getElementById("ct-title").textContent = state.title || "Đóng ticket";
    setErrors(state.systemError ? [state.systemError] : []);
    syncSubtitle();

    const list = filtered();
    const pageSize = Math.max(1, Number(state.pageSize) || 15);
    const totalPages = Math.max(1, Math.ceil(list.length / pageSize));
    if (state.currentPage > totalPages) state.currentPage = totalPages;
    if (state.currentPage < 1) state.currentPage = 1;
    const startIdx = (state.currentPage - 1) * pageSize;
    const visible = list.slice(startIdx, startIdx + pageSize);

    const tbody = document.getElementById("ct-tbody");
    if (!state.tickets.length) {
      const msg = state.systemError
        ? "Chưa có ticket nào để đóng. Rê chuột vào biểu tượng cảnh báo góc trên phải để xem chi tiết lỗi."
        : "Chưa có ticket nào để đóng.";
      tbody.innerHTML = `<tr><td colspan="6" class="empty">${msg}</td></tr>`;
    } else if (!visible.length) {
      tbody.innerHTML = `<tr><td colspan="6" class="empty">Không có ticket phù hợp bộ lọc.</td></tr>`;
    } else {
      const maxReached = state.selected.size >= state.maxSelect;
      tbody.innerHTML = visible.map((t) => {
        const code = t.code;
        const isTempClosing = state.tempClosing.has(code);
        const isSel = state.selected.has(code) && t.selectable;
        const atCap = !isSel && maxReached && t.selectable && !state.submitted && !state.sending;
        const chkDisabled = !t.selectable || state.submitted || state.sending || isTempClosing || atCap;
        const chkTip = atCap ? `Mỗi lượt đóng tối đa ${state.maxSelect} ticket` : "";
        const url = sdpTicketUrl(t.id, state.sdpBaseUrl);
        const desc = String(t.description || "").slice(0, 96);

        // Column 4: Trạng thái ticket
        let ticketStHtml = "";
        const showClosedInstead = t.closeStatus === "DA_DONG" && String(t.status || "").trim().toLowerCase() !== "closed";
        if (showClosedInstead) {
          ticketStHtml = `<span class="badge badge-ok">Đã đóng</span>`;
        } else if (t.status) {
          ticketStHtml = `<span class="badge ${statusBadge(t.status)}">${esc(t.status)}</span>`;
        }
        if (isTempClosing) {
          ticketStHtml += `<span class="badge badge-info">Đang đóng</span>`;
        } else if (t.closeStatus === "LOI") {
          const cm = CLOSE_META.LOI;
          ticketStHtml += `<span class="badge ${cm.cls}">${esc(cm.label)}</span>`;
          if (t.closeDetail) ticketStHtml += `<div class="st-detail err">${esc(t.closeDetail)}</div>`;
        } else if (t.closeStatus === "KHONG_RO") {
          const cm = CLOSE_META.KHONG_RO;
          ticketStHtml += `<span class="badge ${cm.cls}">${esc(cm.label)}</span>`;
          const extra = t.closeDetail || t.warning;
          if (extra) ticketStHtml += `<div class="st-detail warn">${esc(extra)}</div>`;
        }

        // Column 5: Xử lý
        const pm = PROCESS_META[t.processStatus] || PROCESS_META.CHUA_XU_LY;
        const procDetailHtml = t.processDetail ? `<div class="proc-detail">${esc(t.processDetail)}</div>` : "";
        const warnHtml = t.warning ? `<div class="res-warn">⚠ ${esc(t.warning)}</div>` : "";
        const procHtml = `<div class="proc-stack"><span class="badge ${pm.cls}">${esc(pm.label)}</span>${procDetailHtml}${warnHtml}</div>`;

        // Column 6: Thao tác (Mail icon only)
        const mInfo = getMailIconInfo(t);
        const canceled = isCanceledStatus(t);
        const mailDisabled = canceled || state.submitted || state.sending || state.tempMailing.has(code);
        const mailTip = state.tempMailing.has(code)
          ? "Đang gửi mail"
          : (canceled ? "Ticket đã hủy, không gửi mail" : mInfo.tip);
        const mailHtml = `<button type="button" class="icon-btn ct-mail-btn ${mInfo.cls}" data-code="${esc(code)}" aria-label="${esc(mailTip)}" title="${esc(mailTip)}" ${mailDisabled ? "disabled" : ""}>${mInfo.icon}</button>`;

        return `<tr class="${isSel ? "selected" : ""} ${!t.selectable ? "row-locked" : ""}">
          <td class="ct-col-chk"><input type="checkbox" class="chk ct-row-chk" data-code="${esc(code)}" ${isSel ? "checked" : ""} ${chkDisabled ? "disabled" : ""} ${chkTip ? `title="${esc(chkTip)}"` : ""} /></td>
          <td class="ct-col-code">
            ${url
              ? `<button type="button" class="link-btn ct-open" data-url="${esc(url)}">#${esc(code)}</button>`
              : `<strong>#${esc(code)}</strong>`}
          </td>
          <td class="ct-col-desc">
            <div class="subj">${esc(t.subject || "(Không tiêu đề)")}</div>
            ${desc ? `<div class="ct-sub-desc">${esc(desc)}</div>` : ""}
            ${t.requesterName ? `<div class="ct-sub-req">Người gửi: ${esc(t.requesterName)}</div>` : ""}
          </td>
          <td class="ct-col-ticket-st"><div class="st-stack">${ticketStHtml}</div></td>
          <td class="ct-col-proc">${procHtml}</td>
          <td class="ct-col-act"><div class="act-group">${mailHtml}</div></td>
        </tr>`;
      }).join("");
    }

    // Header select-all checkbox: all eligible (selectable && !warning) in current filter across ALL pages
    const eligibleFiltered = list.filter((t) => t.selectable && !t.warning);
    const selAllEl = document.getElementById("ct-select-all");
    const eligibleSelectedCount = eligibleFiltered.filter((t) => state.selected.has(t.code)).length;
    const remainingSlots = state.maxSelect - (state.selected.size - eligibleSelectedCount);
    selAllEl.disabled = eligibleFiltered.length === 0 || state.submitted || state.sending;
    selAllEl.checked =
      eligibleFiltered.length > 0 &&
      remainingSlots > 0 &&
      eligibleSelectedCount >= Math.min(eligibleFiltered.length, remainingSlots);

    tbody.querySelectorAll(".ct-row-chk").forEach((el) => {
      el.addEventListener("change", (ev) => {
        const c = ev.target.getAttribute("data-code");
        const tk = state.tickets.find((t) => t.code === c);
        if (!tk || !tk.selectable || state.submitted || state.sending) return;
        if (ev.target.checked) {
          if (state.selected.size < state.maxSelect) state.selected.add(c);
        } else {
          state.selected.delete(c);
        }
        state.confirmWarnOpen = false;
        render();
      });
    });
    tbody.querySelectorAll(".ct-open").forEach((el) => {
      el.addEventListener("click", () => openLink(el.getAttribute("data-url")));
    });
    tbody.querySelectorAll(".ct-mail-btn").forEach((el) => {
      el.addEventListener("click", (ev) => {
        ev.stopPropagation();
        const c = el.getAttribute("data-code");
        const tk = state.tickets.find((t) => t.code === c);
        if (tk) openMailPopover(tk, el);
      });
    });

    renderFooter(totalPages);
  }

  async function executeClose() {
    if (state.submitted || state.sending) return;
    const chosen = selectedInScreenOrder();
    if (!chosen.length) return;

    closeActiveOverlay(false);
    state.sending = true;
    state.confirmWarnOpen = false;
    render();

    const ticketCodes = chosen.map((t) => t.code);
    const mailTicketCodes = state.sendMail
      ? chosen.filter(isMailEligibleForFooter).map((t) => t.code)
      : [];

    const mailText = mailTicketCodes.length
      ? mailTicketCodes.map((c) => "#" + c).join(", ")
      : "không";
    const msg = `Đồng ý đóng các ticket: ${ticketCodes.map((c) => "#" + c).join(", ")} (gửi mail báo requester: ${mailText}).`;

    await updateModelContext(
      `Technician xác nhận đóng ${ticketCodes.length} ticket`,
      {
        confirmed: true,
        action: "dong_nhieu_ticket",
        ticketCodes,
        mailTicketCodes,
        resolutions: [],
      }
    );
    const ok = await sendMessage(msg, true);
    state.sending = false;
    if (ok) {
      ticketCodes.forEach((c) => state.tempClosing.add(c));
      state.submitted = true;
      showToast(`Đã chuyển cho agent đóng ${ticketCodes.length} ticket`);
    }
    render();
  }

  function applyData(data) {
    if (!data || typeof data !== "object") return;
    closeActiveOverlay(false);
    if (data.title) state.title = String(data.title);
    if (data.sdpBaseUrl) state.sdpBaseUrl = String(data.sdpBaseUrl);
    if (data.systemError !== undefined) state.systemError = String(data.systemError || "");
    if (data.pageSize !== undefined && Number(data.pageSize) >= 1) {
      state.pageSize = Math.min(50, Number(data.pageSize));
    }
    if (data.maxSelect !== undefined && Number(data.maxSelect) >= 1) {
      state.maxSelect = Math.min(50, Number(data.maxSelect));
    }
    if (Array.isArray(data.tickets)) {
      const validMail = { CHUA_GUI: 1, DA_GUI: 1, LOI: 1, KHONG_RO: 1 };
      const hasSelectedFlag = data.tickets.some((t) => t && typeof t.selected === "boolean");
      state.tickets = data.tickets.map((t) => {
        const code = normTicketCode(t.code);
        const ms = String(t.mailStatus || "CHUA_GUI").trim().toUpperCase();
        return Object.assign({}, t, {
          code,
          selectable: t.selectable !== undefined ? Boolean(t.selectable) : true,
          preselected: Boolean(t.preselected),
          selected: typeof t.selected === "boolean" ? t.selected : undefined,
          warning: String(t.warning || ""),
          processStatus: String(t.processStatus || "CHUA_XU_LY").toUpperCase(),
          closeStatus: String(t.closeStatus || "CHO_DONG").toUpperCase(),
          mailStatus: validMail[ms] ? ms : "CHUA_GUI",
          mailDetail: String(t.mailDetail || ""),
          mailDraft: String(t.mailDraft || ""),
        });
      });
      state.selected = new Set();
      let preCount = 0;
      state.tickets.forEach((t) => {
        const want = hasSelectedFlag ? t.selected === true : t.preselected;
        if (t.selectable && want && preCount < state.maxSelect) {
          state.selected.add(t.code);
          preCount++;
        }
      });
      state.mailDrafts = {};
      state.sendMail = false;
      state.confirmWarnOpen = false;
      state.tempClosing = new Set();
      state.tempMailing = new Set();
      state.submitted = false;
      state.sending = false;
      state.currentPage = 1;
    }
    render();
  }

  document.getElementById("ct-search").addEventListener("input", (ev) => {
    closeActiveOverlay(false);
    state.query = ev.target.value;
    state.currentPage = 1;
    render();
  });

  document.querySelectorAll("#ct-filters .pill").forEach((btn) => {
    btn.addEventListener("click", () => {
      closeActiveOverlay(false);
      document.querySelectorAll("#ct-filters .pill").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.filter = btn.getAttribute("data-filter") || "all";
      state.currentPage = 1;
      render();
    });
  });

  document.getElementById("ct-select-all").addEventListener("change", () => {
    if (state.submitted || state.sending) return;
    const eligible = filtered().filter((t) => t.selectable && !t.warning);
    if (!eligible.length) return;
    const allSelectedOrCapped = eligible.every((t) => state.selected.has(t.code)) ||
      (state.selected.size >= state.maxSelect && eligible.some((t) => state.selected.has(t.code)));
    if (allSelectedOrCapped) {
      eligible.forEach((t) => state.selected.delete(t.code));
    } else {
      eligible.forEach((t) => {
        if (state.selected.size < state.maxSelect) state.selected.add(t.code);
      });
    }
    state.confirmWarnOpen = false;
    render();
  });

  document.getElementById("ct-mail-chk").addEventListener("change", (ev) => {
    state.sendMail = Boolean(ev.target.checked);
  });

  document.getElementById("ct-clear").addEventListener("click", () => {
    if (state.submitted || state.sending) return;
    state.selected.clear();
    state.sendMail = false;
    state.confirmWarnOpen = false;
    render();
  });

  document.getElementById("ct-cancel").addEventListener("click", async () => {
    if (state.submitted || state.sending) return;
    closeActiveOverlay(false);
    state.sending = true;
    render();
    await updateModelContext("Technician chọn chưa đóng ticket.", {
      confirmed: false,
      action: "dong_nhieu_ticket",
    });
    const ok = await sendMessage("Chưa đóng ticket nào.", true);
    state.sending = false;
    if (ok) {
      state.submitted = true;
      showToast("Đã gửi phản hồi chưa đóng ticket.");
    }
    render();
  });

  document.getElementById("ct-submit").addEventListener("click", async () => {
    if (state.submitted || state.sending) return;
    const chosen = selectedInScreenOrder();
    if (!chosen.length) return;
    const hasWarn = chosen.some((t) => Boolean(t.warning));
    if (hasWarn) {
      state.confirmWarnOpen = true;
      renderConfirmStrip();
      return;
    }
    await executeClose();
  });

  document.addEventListener("keydown", (ev) => {
    if (ev.key === "Escape" && activeOverlay) {
      ev.preventDefault();
      closeActiveOverlay(true);
    }
  });

  document.addEventListener("click", (ev) => {
    if (!activeOverlay) return;
    if (activeOverlay.contains(ev.target)) return;
    if (activeAnchor && activeAnchor.contains(ev.target)) return;
    closeActiveOverlay(true);
  });

  window.ILVGMcpApp.init({
    appName: "ilvg-close-ticket",
    onToolInput: (args) => { if (args && typeof args === "object") applyData(args); },
    onToolResult: (data) => applyData(data),
  });
})();
"""


def render_close_ticket() -> str:
    return build_mcp_app_html("Đóng ticket", _BODY, _CSS, _JS)
