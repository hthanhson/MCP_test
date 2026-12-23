"""ui://ilvg/ticket-queue.html — ILVG SDP Ticket Queue with 3 Action Icons, Mail Popover & Close Popup."""

from .shared import build_mcp_app_html

_CSS = """
.row-urgent { border-left: 3px solid var(--err-fg); }
.subj { font-weight: 600; color: var(--text); }
.desc { font-size: 11.5px; color: var(--text-muted); margin-top: 2px; max-width: 380px; }
.pdetail { font-size: 11px; color: var(--text-muted); margin-top: 3px; max-width: 190px; }
.chk { width: 15px; height: 15px; cursor: pointer; accent-color: var(--accent); }
.chk:disabled { cursor: not-allowed; }
.pager {
  display: inline-flex;
  align-items: stretch;
  flex-wrap: nowrap;
}
.pg-btn, .pg-ellipsis {
  min-width: 34px;
  height: 34px;
  padding: 0 9px;
  margin-left: -1px;
  border: 1px solid var(--border);
  background: var(--bg-elevated);
  color: var(--text);
  font-family: inherit;
  font-size: 13px;
  font-weight: 500;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  line-height: 1;
}
.pg-btn:first-child, .pg-ellipsis:first-child {
  margin-left: 0;
  border-top-left-radius: 3px;
  border-bottom-left-radius: 3px;
}
.pg-btn:last-child, .pg-ellipsis:last-child {
  border-top-right-radius: 3px;
  border-bottom-right-radius: 3px;
}
.pg-btn { cursor: pointer; transition: background 0.12s ease; }
.pg-btn:hover:not(:disabled):not(.active) { background: var(--bg-hover); }
.pg-btn.active {
  position: relative;
  z-index: 1;
  background: #2fa4f5;
  border-color: #2fa4f5;
  color: #ffffff;
  font-weight: 700;
}
:root[data-theme="dark"] .pg-btn.active {
  background: #2b8fe0;
  border-color: #2b8fe0;
  color: #ffffff;
}
.pg-btn svg { width: 15px; height: 15px; display: block; }
.pg-ellipsis { color: var(--text-muted); cursor: default; user-select: none; }
.row-locked { opacity: 0.82; }
.tq-table { width: 100%; table-layout: fixed; }
.tq-table th, .tq-table td { vertical-align: middle; }
.tq-col-chk { width: 34px; text-align: center; padding-left: 6px; padding-right: 4px; }
.tq-col-code { width: 80px; }
.tq-col-desc { width: auto; }
.tq-col-ps { width: 112px; text-align: center; }
.tq-col-st { width: 114px; text-align: center; }
.tq-col-due { width: 98px; text-align: center; white-space: normal; word-break: break-word; }
.tq-col-act { width: 116px; text-align: center; white-space: nowrap; }
.tq-table thead th.tq-col-chk,
.tq-table thead th.tq-col-ps,
.tq-table thead th.tq-col-st,
.tq-table thead th.tq-col-due,
.tq-table thead th.tq-col-act { text-align: center; }
.tq-table td.tq-col-ps .pdetail { margin: 3px auto 0; max-width: 100%; text-align: center; }
.act-dash { color: var(--text-subtle); padding: 0 8px; display: inline-block; }
.tq-table .chk { vertical-align: middle; margin: 0; }
.tq-table .desc { max-width: none; }
.tq-table .badge { vertical-align: middle; }
"""

_BODY = """
<div class="header">
  <div>
    <h1 class="header-title" id="tq-title">Danh sách ticket ILVG đang mở</h1>
    <p class="header-sub" id="tq-sub">Đang chờ dữ liệu từ agent...</p>
  </div>
  <div class="header-actions">
    <!--err-icon-->
    <button type="button" class="btn btn-sm" id="tq-load-more" style="display:none">Xem tiếp</button>
    <button type="button" class="btn btn-sm" id="btn-display-mode" onclick="ILVGMcpApp.toggleDisplayMode()">Toàn màn hình</button>
  </div>
</div>

<div class="kpi-row" id="tq-kpis"></div>

<div class="toolbar">
  <input type="search" id="tq-search" class="input input-search" placeholder="Tìm theo mã, tiêu đề, mô tả, người gửi..." />
  <div class="pill-group" id="tq-filters">
    <button type="button" class="pill active" data-filter="all">Tất cả</button>
    <button type="button" class="pill" data-filter="ps:CHUA_XU_LY">Chưa xử lý</button>
    <button type="button" class="pill" data-filter="ps:DA_XU_LY">Đã xử lý</button>
    <button type="button" class="pill" data-filter="urgent">Quá hạn / Major</button>
    <button type="button" class="pill" data-filter="st:open">Open</button>
    <button type="button" class="pill" data-filter="st:in progress">In Progress</button>
    <button type="button" class="pill" data-filter="st:on hold">On Hold</button>
  </div>
</div>

<div class="table-wrap">
  <table class="tq-table">
    <thead>
      <tr>
        <th class="tq-col-chk"><input type="checkbox" id="tq-select-all" class="chk" title="Chọn tất cả dòng khả dụng trên trang này" /></th>
        <th class="tq-col-code">Mã</th>
        <th class="tq-col-desc">Tiêu đề &amp; Mô tả</th>
        <th class="tq-col-ps">Trạng thái</th>
        <th class="tq-col-st">Tình trạng ticket</th>
        <th class="tq-col-due">Hạn xử lý</th>
        <th class="tq-col-act">Thao tác</th>
      </tr>
    </thead>
    <tbody id="tq-tbody">
      <tr><td colspan="7" class="empty">Chưa có ticket nào.</td></tr>
    </tbody>
  </table>
</div>

<div class="footer-bar">
  <div class="pager" id="tq-pager" role="navigation" aria-label="Phân trang"></div>
  <div class="btn-row">
    <span class="footer-meta" id="tq-selection-info">Đã chọn 0 ticket</span>
    <button type="button" class="btn btn-sm" id="tq-clear" disabled>Bỏ chọn</button>
    <button type="button" class="btn btn-primary" id="tq-process" disabled>Xử lý các ticket đã chọn</button>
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
    sanitizeDelims,
    renderMailFormHtml,
    bindMailForm,
    sendQuickMail,
    positionOverlay,
    restoreBodyMinHeight,
    sdpTicketUrl,
    openLink,
    sendMessage,
    updateModelContext,
    showToast,
    setErrors,
  } = window.ILVGMcpApp;

  const CLOSED_STATUSES = new Set(["closed", "resolved", "canceled", "cancelled"]);
  const PROCESS_META = {
    CHUA_XU_LY: { label: "Chưa xử lý", cls: "badge-neutral", canSelect: true, showProcess: true, showMail: true, showClose: true },
    LOI: { label: "Lỗi", cls: "badge-err", canSelect: true, showProcess: true, showMail: true, showClose: true, retry: true },
    CAN_BAN_XEM: { label: "Cần bạn xem", cls: "badge-orange", canSelect: false, showProcess: false, showMail: true, showClose: true },
    DA_XU_LY: { label: "Đã xử lý", cls: "badge-ok", canSelect: false, showProcess: false, showMail: true, showClose: true },
    CHO_XAC_NHAN: { label: "Chờ xác nhận", cls: "badge-warn", canSelect: false, showProcess: false, showMail: false, showClose: true },
    DANG_XU_LY: { label: "Đang xử lý", cls: "badge-info", canSelect: false, showProcess: false, showMail: false, showClose: false, temp: true },
    DANG_GUI_MAIL: { label: "Đang gửi mail", cls: "badge-info", canSelect: false, showProcess: false, showMail: false, showClose: false, temp: true },
    DANG_DONG: { label: "Đang đóng", cls: "badge-info", canSelect: false, showProcess: false, showMail: false, showClose: false, temp: true },
  };

  let state = {
    title: "Danh sách ticket ILVG đang mở",
    tickets: [],
    pageSize: 15,
    totalCount: null,
    hasMore: false,
    sdpBaseUrl: "",
    systemError: "",
    filter: "all",
    query: "",
    currentPage: 1,
    selected: new Set(),
    tempStates: {},
    mailDrafts: {},
    closeDrafts: {},
    sending: false,
    loadMoreSent: false,
  };

  let activeOverlay = null;
  let activeAnchor = null;

  function isClosedStatus(t) {
    return CLOSED_STATUSES.has(String((t && t.status) || "").trim().toLowerCase());
  }

  function rawProcessStatus(t) {
    const ps = String((t && t.processStatus) || "CHUA_XU_LY").trim().toUpperCase();
    return PROCESS_META[ps] && !PROCESS_META[ps].temp ? ps : "CHUA_XU_LY";
  }

  function effectiveProcessStatus(t) {
    const code = normTicketCode(t.code || t.id);
    if (state.tempStates[code]) return state.tempStates[code];
    return rawProcessStatus(t);
  }

  function rowCapabilities(t) {
    if (isClosedStatus(t)) {
      return { closed: true, canSelect: false, showProcess: false, showMail: false, showClose: false, temp: false };
    }
    const ps = effectiveProcessStatus(t);
    const meta = PROCESS_META[ps] || PROCESS_META.CHUA_XU_LY;
    return {
      closed: false,
      canSelect: Boolean(meta.canSelect),
      showProcess: Boolean(meta.showProcess),
      showMail: Boolean(meta.showMail),
      showClose: Boolean(meta.showClose),
      retry: Boolean(meta.retry),
      temp: Boolean(meta.temp),
    };
  }

  function pruneSelected() {
    const allowed = new Set();
    state.tickets.forEach((t) => {
      if (rowCapabilities(t).canSelect) allowed.add(normTicketCode(t.code || t.id));
    });
    Array.from(state.selected).forEach((c) => {
      if (!allowed.has(c)) state.selected.delete(c);
    });
  }

  function statusBadge(st) {
    const s = String(st || "").toLowerCase();
    if (s === "open") return "badge-info";
    if (s === "in progress") return "badge-warn";
    if (s === "resolved" || s === "closed") return "badge-ok";
    if (s === "on hold") return "badge-neutral";
    return "badge-neutral";
  }

  function filtered() {
    const q = state.query.trim().toLowerCase();
    return state.tickets.filter((t) => {
      const st = String(t.status || "").toLowerCase();
      const ps = effectiveProcessStatus(t);
      if (state.filter === "urgent" && !t.isOverdue && !t.isMajorIncident) return false;
      else if (state.filter === "ps:CHUA_XU_LY" && ps !== "CHUA_XU_LY") return false;
      else if (state.filter === "ps:DA_XU_LY" && ps !== "DA_XU_LY") return false;
      else if (state.filter.startsWith("st:") && st !== state.filter.slice(3)) return false;
      if (q) {
        const hay = [t.code, t.subject, t.description, t.requesterName, t.category, t.processDetail].join(" ").toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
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

  function getOrCreateMailDraft(code) {
    if (!state.mailDrafts[code]) {
      state.mailDrafts[code] = { ccRaw: "", subject: "", body: DEFAULT_MAIL_BODY, sent: false, sending: false };
    }
    return state.mailDrafts[code];
  }

  function getOrCreateCloseDraft(ticket) {
    const code = normTicketCode(ticket.code || ticket.id);
    if (!state.closeDrafts[code]) {
      const isDone = rawProcessStatus(ticket) === "DA_XU_LY";
      state.closeDrafts[code] = {
        resolution: isDone ? String(ticket.processDetail || "") : "",
        sendEmail: false,
        sending: false,
      };
    }
    return state.closeDrafts[code];
  }

  function openMailPopover(ticket, anchorEl) {
    const wasSame = activeOverlay && activeOverlay.getAttribute("data-kind") === "mail" && activeAnchor === anchorEl;
    closeActiveOverlay(false);
    if (wasSame) return;

    const code = normTicketCode(ticket.code || ticket.id);
    const draft = getOrCreateMailDraft(code);
    const target = {
      ticketCode: code,
      requesterName: ticket.requesterName || "",
      requesterEmail: ticket.requesterEmail || "",
    };

    const el = document.createElement("div");
    el.className = "ilvg-popover";
    el.setAttribute("role", "dialog");
    el.setAttribute("aria-label", `Gửi mail cho requester ticket #${code}`);
    el.setAttribute("data-kind", "mail");
    el.innerHTML = `
      <div class="pop-head">
        <div>
          <h2 class="pop-title">Gửi mail cho requester</h2>
          <div class="pop-sub">Ticket #${esc(code)}</div>
        </div>
        <button type="button" class="icon-btn" id="pop-close-x" aria-label="Đóng" data-tip="Đóng">${ICONS.closeX}</button>
      </div>
      ${renderMailFormHtml("popm", target, draft)}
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

    bindMailForm("popm", draft, sendBtn, () => positionOverlay(el, anchorEl));

    sendBtn.addEventListener("click", async () => {
      if (draft.sending || draft.sent || sendBtn.disabled) return;
      draft.sending = true;
      sendBtn.disabled = true;
      cancelBtn.disabled = true;
      const ok = await sendQuickMail(code, draft);
      draft.sending = false;
      if (ok) {
        draft.sent = true;
        state.tempStates[code] = "DANG_GUI_MAIL";
        state.selected.delete(code);
        closeActiveOverlay(true);
        showToast("Đã chuyển mail cho agent gửi");
        render();
      } else {
        cancelBtn.disabled = false;
        sendBtn.disabled = false;
      }
    });

    const firstInput = el.querySelector("#popm-cc");
    if (firstInput && !firstInput.disabled) firstInput.focus();
  }

  function openClosePopup(ticket, anchorEl) {
    const wasSame = activeOverlay && activeOverlay.getAttribute("data-kind") === "close" && activeAnchor === anchorEl;
    closeActiveOverlay(false);
    if (wasSame) return;

    const code = normTicketCode(ticket.code || ticket.id);
    const ps = rawProcessStatus(ticket);
    const draft = getOrCreateCloseDraft(ticket);

    let warnText = "";
    if (ps === "CHO_XAC_NHAN") {
      warnText = "Ticket đang có thao tác chờ xác nhận ở thẻ khác. Đóng ticket không hủy thao tác đó.";
    } else if (ps === "CHUA_XU_LY" || ps === "CAN_BAN_XEM" || ps === "LOI") {
      warnText = "Ticket này chưa được xử lý xong.";
    }

    const el = document.createElement("div");
    el.className = "ilvg-popover";
    el.setAttribute("role", "dialog");
    el.setAttribute("aria-label", `Xác nhận đóng ticket #${code}`);
    el.setAttribute("data-kind", "close");
    el.innerHTML = `
      <div class="pop-head">
        <div>
          <h2 class="pop-title">Đóng ticket #${esc(code)}?</h2>
          <div class="pop-sub">${esc(ticket.subject || "")}</div>
        </div>
        <button type="button" class="icon-btn" id="pop-close-x" aria-label="Đóng" data-tip="Đóng">${ICONS.closeX}</button>
      </div>
      <div class="pop-sub">Ticket sẽ chuyển sang Closed trên SDP.</div>
      ${warnText ? `<div class="banner banner-warn">${esc(warnText)}</div>` : ""}
      <div class="field">
        <label for="popc-res">Kết quả xử lý (không bắt buộc)</label>
        <textarea id="popc-res" class="textarea" rows="2">${esc(draft.resolution)}</textarea>
      </div>
      <label style="display:flex;align-items:center;gap:6px;cursor:pointer;font-size:12.5px">
        <input type="checkbox" class="chk" id="popc-mail" ${draft.sendEmail ? "checked" : ""} />
        Gửi mail báo requester
      </label>
      <div class="pop-foot">
        <button type="button" class="btn btn-sm" id="popc-no">Không</button>
        <button type="button" class="btn btn-primary btn-sm" id="popc-yes">Đóng ticket</button>
      </div>
    `;
    document.body.appendChild(el);
    activeOverlay = el;
    activeAnchor = anchorEl;
    positionOverlay(el, anchorEl);

    const closeX = el.querySelector("#pop-close-x");
    const noBtn = el.querySelector("#popc-no");
    const yesBtn = el.querySelector("#popc-yes");
    const resEl = el.querySelector("#popc-res");
    const mailEl = el.querySelector("#popc-mail");

    closeX.addEventListener("click", () => closeActiveOverlay(true));
    noBtn.addEventListener("click", () => closeActiveOverlay(true));
    resEl.addEventListener("input", () => { draft.resolution = resEl.value; });
    mailEl.addEventListener("change", () => { draft.sendEmail = Boolean(mailEl.checked); });

    yesBtn.addEventListener("click", async () => {
      if (draft.sending) return;
      draft.sending = true;
      yesBtn.disabled = true;
      noBtn.disabled = true;

      const cleanRes = sanitizeDelims(draft.resolution || "").trim();
      const sendMailLabel = draft.sendEmail ? "có" : "không";
      const msg = cleanRes
        ? `Đồng ý đóng ticket #${code} (gửi mail báo requester: ${sendMailLabel}).\nKết quả xử lý:\n<<<\n${cleanRes}\n>>>`
        : `Đồng ý đóng ticket #${code} (gửi mail báo requester: ${sendMailLabel}).`;

      await updateModelContext(
        `Technician xác nhận đóng ticket #${code}`,
        {
          confirmed: true,
          action: "dong_ticket",
          ticketCode: code,
          resolution: cleanRes,
          sendEmail: Boolean(draft.sendEmail),
        }
      );
      const ok = await sendMessage(msg, true);
      draft.sending = false;
      if (ok) {
        state.tempStates[code] = "DANG_DONG";
        state.selected.delete(code);
        closeActiveOverlay(true);
        showToast("Đã chuyển yêu cầu đóng ticket cho agent");
        render();
      } else {
        yesBtn.disabled = false;
        noBtn.disabled = false;
      }
    });

    // Focus "Không" by default to prevent accidental Enter confirmation
    noBtn.focus();
  }

  function buildPageItems(current, total) {
    if (total <= 5) {
      const arr = [];
      for (let i = 1; i <= total; i++) arr.push(i);
      return arr;
    }
    if (current <= 2) return [1, 2, "...", total];
    if (current === 3) return [1, 2, 3, 4, "...", total];
    if (current >= total - 1) return [1, "...", total - 1, total];
    if (current === total - 2) return [1, "...", total - 3, total - 2, total - 1, total];
    return [1, "...", current - 1, current, current + 1, "...", total];
  }

  function renderPager(totalPages) {
    const pager = document.getElementById("tq-pager");
    const items = buildPageItems(state.currentPage, totalPages);
    const parts = [];
    if (state.currentPage > 1) {
      parts.push(
        `<button type="button" class="pg-btn" data-page="${state.currentPage - 1}" aria-label="Trang trước">` +
        `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m15 6-6 6 6 6" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>` +
        `</button>`
      );
    }
    items.forEach((it) => {
      if (it === "...") {
        parts.push(`<span class="pg-ellipsis" aria-hidden="true">...</span>`);
      } else {
        const active = it === state.currentPage;
        parts.push(
          `<button type="button" class="pg-btn ${active ? "active" : ""}" data-page="${it}" ${active ? 'aria-current="page"' : ""}>${it}</button>`
        );
      }
    });
    if (state.currentPage < totalPages) {
      parts.push(
        `<button type="button" class="pg-btn" data-page="${state.currentPage + 1}" aria-label="Trang sau">` +
        `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m9 6 6 6-6 6" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>` +
        `</button>`
      );
    }
    pager.innerHTML = parts.join("");
    pager.querySelectorAll(".pg-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const p = Number(btn.getAttribute("data-page"));
        if (!Number.isFinite(p) || p === state.currentPage || p < 1 || p > totalPages) return;
        closeActiveOverlay(false);
        state.currentPage = p;
        render();
      });
    });
  }

  function renderActionCell(t, code, caps) {
    if (caps.closed) {
      return `<span class="act-dash">-</span>`;
    }
    const dis = state.sending || caps.temp ? "disabled" : "";
    const procTip = caps.retry ? `Thử lại ticket #${code}` : `Xử lý ticket #${code}`;
    const procIcon = caps.retry ? ICONS.retryArrow : ICONS.playCircle;
    const procHtml = caps.showProcess
      ? `<button type="button" class="icon-btn tq-act-process" data-code="${esc(code)}" aria-label="${esc(procTip)}" data-tip="${esc(procTip)}" ${dis}>${procIcon}</button>`
      : `<span class="act-spacer" aria-hidden="true"></span>`;
    const mailHtml = caps.showMail
      ? `<button type="button" class="icon-btn tq-act-mail" data-code="${esc(code)}" aria-label="${esc("Gửi mail cho requester #" + code)}" data-tip="${esc("Gửi mail cho requester #" + code)}" ${dis}>${ICONS.envelope}</button>`
      : `<span class="act-spacer" aria-hidden="true"></span>`;
    const closeHtml = caps.showClose
      ? `<button type="button" class="icon-btn tq-act-close" data-code="${esc(code)}" aria-label="${esc("Đóng ticket #" + code)}" data-tip="${esc("Đóng ticket #" + code)}" ${dis}>${ICONS.closeX}</button>`
      : `<span class="act-spacer" aria-hidden="true"></span>`;
    return `<div class="act-group">${procHtml}${mailHtml}${closeHtml}</div>`;
  }

  function render() {
    pruneSelected();
    document.getElementById("tq-title").textContent = state.title;
    setErrors(state.systemError ? [state.systemError] : []);

    const all = state.tickets;
    const openTotal = all.filter((t) => !isClosedStatus(t)).length;
    const processedTotal = all.filter((t) => String(t.processStatus || "").toUpperCase() === "DA_XU_LY").length;
    const urgent = all.filter((t) => (t.isOverdue || t.isMajorIncident) && !isClosedStatus(t)).length;
    const openC = all.filter((t) => String(t.status || "").toLowerCase() === "open").length;
    const holdC = all.filter((t) => String(t.status || "").toLowerCase() === "on hold").length;

    const list = filtered();
    const pageSize = Math.max(1, Number(state.pageSize) || 15);
    const totalPages = Math.max(1, Math.ceil(list.length / pageSize));
    if (state.currentPage > totalPages) state.currentPage = totalPages;
    if (state.currentPage < 1) state.currentPage = 1;
    const startIdx = (state.currentPage - 1) * pageSize;
    const visible = list.slice(startIdx, startIdx + pageSize);
    const rangeFrom = list.length ? startIdx + 1 : 0;
    const rangeTo = startIdx + visible.length;

    let subText = `Trang ${state.currentPage}/${totalPages} · ${rangeFrom}–${rangeTo} / ${list.length} ticket đã tải`;
    if (state.totalCount !== null && state.totalCount !== undefined && Number.isFinite(Number(state.totalCount))) {
      subText += ` · tổng ${Number(state.totalCount)}`;
    }
    document.getElementById("tq-sub").textContent = subText;

    document.getElementById("tq-kpis").innerHTML =
      `<div class="kpi info"><div class="kpi-label">Tổng đang mở</div><div class="kpi-value">${openTotal}</div></div>` +
      `<div class="kpi ok"><div class="kpi-label">Đã xử lý</div><div class="kpi-value">${processedTotal}/${all.length}</div></div>` +
      `<div class="kpi err"><div class="kpi-label">Quá hạn / Major</div><div class="kpi-value">${urgent}</div></div>` +
      `<div class="kpi"><div class="kpi-label">Open</div><div class="kpi-value">${openC}</div></div>` +
      `<div class="kpi warn"><div class="kpi-label">On Hold</div><div class="kpi-value">${holdC}</div></div>`;

    const tbody = document.getElementById("tq-tbody");
    if (!visible.length) {
      const msg = state.systemError
        ? "Không tải được danh sách ticket. Rê chuột vào biểu tượng cảnh báo góc trên phải để xem chi tiết lỗi."
        : "Không có ticket phù hợp bộ lọc.";
      tbody.innerHTML = `<tr><td colspan="7" class="empty">${msg}</td></tr>`;
    } else {
      tbody.innerHTML = visible.map((t) => {
        const code = normCode(t.code || t.id);
        const ps = effectiveProcessStatus(t);
        const pMeta = PROCESS_META[ps] || PROCESS_META.CHUA_XU_LY;
        const caps = rowCapabilities(t);
        const chkDisabled = !caps.canSelect || state.sending;
        const isSel = state.selected.has(code) && caps.canSelect;
        const isUrg = Boolean(t.isOverdue || t.isMajorIncident);
        const url = sdpTicketUrl(t.id, state.sdpBaseUrl);
        const desc = String(t.description || "").slice(0, 96);
        const flags = [];
        if (t.isOverdue) flags.push(`<span class="badge badge-err">Quá hạn</span>`);
        if (t.isMajorIncident) flags.push(`<span class="badge badge-err">Major</span>`);
        return `<tr class="${isSel ? "selected" : ""} ${isUrg ? "row-urgent" : ""} ${!caps.canSelect ? "row-locked" : ""}">
          <td class="tq-col-chk"><input type="checkbox" class="chk tq-row-chk" data-code="${esc(code)}" ${isSel ? "checked" : ""} ${chkDisabled ? "disabled" : ""} /></td>
          <td class="tq-col-code">
            ${url
              ? `<button type="button" class="link-btn tq-open" data-url="${esc(url)}">#${esc(code)}</button>`
              : `<strong>#${esc(code)}</strong>`}
            ${flags.length ? `<div style="margin-top:4px;display:flex;gap:3px;flex-wrap:wrap">${flags.join("")}</div>` : ""}
          </td>
          <td class="tq-col-desc">
            <div class="subj">${esc(t.subject || "(Không tiêu đề)")}</div>
            ${desc ? `<div class="desc">${esc(desc)}</div>` : ""}
            ${t.requesterName ? `<div class="muted" style="font-size:11px;margin-top:2px">Người gửi: ${esc(t.requesterName)}</div>` : ""}
          </td>
          <td class="tq-col-ps">
            <span class="badge ${pMeta.cls}">${esc(pMeta.label)}</span>
            ${t.processDetail ? `<div class="pdetail">${esc(t.processDetail)}</div>` : ""}
          </td>
          <td class="tq-col-st"><span class="badge ${statusBadge(t.status)}">${esc(t.status || "-")}</span></td>
          <td class="tq-col-due mono muted">${esc(t.dueBy || "-")}</td>
          <td class="tq-col-act">${renderActionCell(t, code, caps)}</td>
        </tr>`;
      }).join("");
    }

    renderPager(totalPages);
    const loadMoreBtn = document.getElementById("tq-load-more");
    loadMoreBtn.style.display = state.hasMore ? "inline-flex" : "none";
    loadMoreBtn.disabled = state.loadMoreSent || state.sending;

    const validSelected = Array.from(state.selected);
    const selCount = validSelected.length;
    document.getElementById("tq-selection-info").textContent =
      selCount > 0 ? `Đã chọn ${selCount} ticket: ${validSelected.map((c) => "#" + c).join(", ")}` : "Đã chọn 0 ticket";
    document.getElementById("tq-process").disabled = selCount === 0 || state.sending;
    document.getElementById("tq-clear").disabled = selCount === 0 || state.sending;

    const selectableVisible = visible.filter((t) => rowCapabilities(t).canSelect);
    const selAllEl = document.getElementById("tq-select-all");
    selAllEl.disabled = selectableVisible.length === 0 || state.sending;
    selAllEl.checked = selectableVisible.length > 0 && selectableVisible.every((t) => state.selected.has(normCode(t.code || t.id)));

    const byCode = new Map();
    state.tickets.forEach((t) => byCode.set(normCode(t.code || t.id), t));

    tbody.querySelectorAll(".tq-row-chk").forEach((el) => {
      el.addEventListener("change", (ev) => {
        const c = ev.target.getAttribute("data-code");
        const tk = byCode.get(c);
        if (!tk || !rowCapabilities(tk).canSelect) return;
        if (ev.target.checked) state.selected.add(c);
        else state.selected.delete(c);
        render();
      });
    });
    tbody.querySelectorAll(".tq-open").forEach((el) => {
      el.addEventListener("click", () => openLink(el.getAttribute("data-url")));
    });
    tbody.querySelectorAll(".tq-act-process").forEach((el) => {
      el.addEventListener("click", async () => {
        if (state.sending) return;
        closeActiveOverlay(false);
        const c = el.getAttribute("data-code");
        await dispatchCodes([c], `xử lý ticket #${c}`);
      });
    });
    tbody.querySelectorAll(".tq-act-mail").forEach((el) => {
      el.addEventListener("click", (ev) => {
        ev.stopPropagation();
        const tk = byCode.get(el.getAttribute("data-code"));
        if (tk) openMailPopover(tk, el);
      });
    });
    tbody.querySelectorAll(".tq-act-close").forEach((el) => {
      el.addEventListener("click", (ev) => {
        ev.stopPropagation();
        const tk = byCode.get(el.getAttribute("data-code"));
        if (tk) openClosePopup(tk, el);
      });
    });
  }

  function normCode(raw) {
    return normTicketCode(raw);
  }

  async function dispatchCodes(codes, messageText) {
    const clean = codes.filter((c) => {
      const tk = state.tickets.find((t) => normCode(t.code || t.id) === c);
      return tk && rowCapabilities(tk).canSelect;
    });
    if (!clean.length || state.sending) return;
    state.sending = true;
    render();

    const selMap = { action: "qtns_xu_ly" };
    clean.forEach((c) => { selMap["sel" + c] = c; });
    await updateModelContext(
      `Technician đã chọn ${clean.length} ticket từ giao diện: ${clean.map((c) => "#" + c).join(", ")}`,
      selMap
    );
    const ok = await sendMessage(messageText);
    state.sending = false;
    if (ok) {
      clean.forEach((c) => {
        state.tempStates[c] = "DANG_XU_LY";
        state.selected.delete(c);
      });
      showToast(`Đã chuyển yêu cầu xử lý ${clean.length} ticket cho agent.`);
    }
    render();
  }

  function applyData(data) {
    if (!data || typeof data !== "object") return;
    closeActiveOverlay(false);
    if (data.title) state.title = data.title;
    if (Array.isArray(data.tickets)) {
      state.tickets = data.tickets;
      state.selected.clear();
      state.tempStates = {};
      state.currentPage = 1;
      state.loadMoreSent = false;
    }
    if (data.pageSize !== undefined && Number(data.pageSize) > 0) {
      state.pageSize = Number(data.pageSize);
    }
    if (data.totalCount !== undefined) state.totalCount = data.totalCount;
    if (data.hasMore !== undefined) state.hasMore = Boolean(data.hasMore);
    if (data.sdpBaseUrl) state.sdpBaseUrl = data.sdpBaseUrl;
    if (data.systemError !== undefined) state.systemError = String(data.systemError || "");
    render();
  }

  document.getElementById("tq-search").addEventListener("input", (ev) => {
    closeActiveOverlay(false);
    state.query = ev.target.value;
    state.currentPage = 1;
    render();
  });

  document.querySelectorAll("#tq-filters .pill").forEach((btn) => {
    btn.addEventListener("click", () => {
      closeActiveOverlay(false);
      document.querySelectorAll("#tq-filters .pill").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.filter = btn.getAttribute("data-filter") || "all";
      state.currentPage = 1;
      render();
    });
  });

  document.getElementById("tq-select-all").addEventListener("change", (ev) => {
    const list = filtered();
    const pageSize = Math.max(1, Number(state.pageSize) || 15);
    const startIdx = (state.currentPage - 1) * pageSize;
    const visible = list.slice(startIdx, startIdx + pageSize);
    visible.forEach((t) => {
      if (!rowCapabilities(t).canSelect) return;
      const c = normCode(t.code || t.id);
      if (ev.target.checked) state.selected.add(c);
      else state.selected.delete(c);
    });
    render();
  });

  document.getElementById("tq-load-more").addEventListener("click", async () => {
    if (state.loadMoreSent || state.sending) return;
    closeActiveOverlay(false);
    if (state.selected.size > 0) {
      showToast(`Bạn đang chọn ${state.selected.size} ticket. Hãy xử lý (hoặc Bỏ chọn) trước khi Xem tiếp.`, true);
      return;
    }
    state.sending = true;
    render();
    const ok = await sendMessage("xem tiếp");
    state.sending = false;
    if (ok) {
      state.loadMoreSent = true;
      showToast("Đang yêu cầu tải lô ticket tiếp theo...");
    }
    render();
  });

  document.getElementById("tq-clear").addEventListener("click", () => {
    state.selected.clear();
    render();
  });

  document.getElementById("tq-process").addEventListener("click", async () => {
    pruneSelected();
    const codes = Array.from(state.selected);
    await dispatchCodes(codes, `xử lý các ticket đã chọn: ${codes.map((c) => "#" + c).join(", ")}`);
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
    appName: "ilvg-ticket-queue",
    onToolInput: (args) => { if (args && typeof args === "object") applyData(args); },
    onToolResult: (data) => applyData(data),
  });
})();
"""


def render_ticket_queue() -> str:
    return build_mcp_app_html("Danh sách ticket ILVG", _BODY, _CSS, _JS)
