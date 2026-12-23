"""ui://ilvg/ticket-queue.html — Interactive ILVG SDP Ticket Queue, Status & Pagination."""

from .shared import build_mcp_app_html

_CSS = """
.row-urgent { border-left: 3px solid var(--err-fg); }
.subj { font-weight: 600; color: var(--text); }
.desc { font-size: 11.5px; color: var(--text-muted); margin-top: 2px; max-width: 390px; }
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
.row-locked { opacity: 0.78; }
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
  <table>
    <thead>
      <tr>
        <th style="width:32px"><input type="checkbox" id="tq-select-all" class="chk" title="Chọn tất cả dòng khả dụng trên trang này" /></th>
        <th>Mã</th>
        <th>Tiêu đề &amp; Mô tả</th>
        <th>Trạng thái</th>
        <th>Tình trạng ticket</th>
        <th>Hạn xử lý</th>
        <th style="text-align:right">Thao tác</th>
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

_JS = """
(function () {
  const { esc, sdpTicketUrl, openLink, sendMessage, updateModelContext, showToast, setErrors } = window.ILVGMcpApp;
  const CLOSED_STATUSES = new Set(["closed", "resolved", "canceled", "cancelled"]);
  const PROCESS_META = {
    CHUA_XU_LY: { label: "Chưa xử lý", cls: "badge-neutral", locked: false },
    CHO_XAC_NHAN: { label: "Chờ xác nhận", cls: "badge-warn", locked: true },
    DA_XU_LY: { label: "Đã xử lý", cls: "badge-ok", locked: true },
    CAN_BAN_XEM: { label: "Cần bạn xem", cls: "badge-orange", locked: false },
    LOI: { label: "Lỗi", cls: "badge-err", locked: false },
    DANG_XU_LY: { label: "Đang xử lý", cls: "badge-info", locked: true },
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
    inFlightCodes: new Set(),
    sending: false,
    loadMoreSent: false,
  };

  function normCode(raw) {
    return String(raw || "").trim().replace(/^#+/, "");
  }

  function effectiveProcessStatus(t) {
    const code = normCode(t.code || t.id);
    if (state.inFlightCodes.has(code)) return "DANG_XU_LY";
    const ps = String(t.processStatus || "CHUA_XU_LY").trim().toUpperCase();
    return PROCESS_META[ps] ? ps : "CHUA_XU_LY";
  }

  function isRowLocked(t) {
    const ps = effectiveProcessStatus(t);
    return Boolean(PROCESS_META[ps] && PROCESS_META[ps].locked);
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
        state.currentPage = p;
        render();
      });
    });
  }

  function render() {
    document.getElementById("tq-title").textContent = state.title;
    setErrors(state.systemError ? [state.systemError] : []);

    const all = state.tickets;
    const openTotal = all.filter((t) => !CLOSED_STATUSES.has(String(t.status || "").trim().toLowerCase())).length;
    const processedTotal = all.filter((t) => String(t.processStatus || "").toUpperCase() === "DA_XU_LY").length;
    const urgent = all.filter((t) => (t.isOverdue || t.isMajorIncident) && !CLOSED_STATUSES.has(String(t.status || "").trim().toLowerCase())).length;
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
        const locked = pMeta.locked || state.sending;
        const isSel = state.selected.has(code) && !pMeta.locked;
        const isUrg = Boolean(t.isOverdue || t.isMajorIncident);
        const url = sdpTicketUrl(t.id, state.sdpBaseUrl);
        const desc = String(t.description || "").slice(0, 96);
        const flags = [];
        if (t.isOverdue) flags.push(`<span class="badge badge-err">Quá hạn</span>`);
        if (t.isMajorIncident) flags.push(`<span class="badge badge-err">Major</span>`);
        return `<tr class="${isSel ? "selected" : ""} ${isUrg ? "row-urgent" : ""} ${pMeta.locked ? "row-locked" : ""}">
          <td><input type="checkbox" class="chk tq-row-chk" data-code="${esc(code)}" ${isSel ? "checked" : ""} ${locked ? "disabled" : ""} /></td>
          <td>
            ${url
              ? `<button type="button" class="link-btn tq-open" data-url="${esc(url)}">#${esc(code)}</button>`
              : `<strong>#${esc(code)}</strong>`}
            ${flags.length ? `<div style="margin-top:4px;display:flex;gap:3px;flex-wrap:wrap">${flags.join("")}</div>` : ""}
          </td>
          <td>
            <div class="subj">${esc(t.subject || "(Không tiêu đề)")}</div>
            ${desc ? `<div class="desc">${esc(desc)}</div>` : ""}
            ${t.requesterName ? `<div class="muted" style="font-size:11px;margin-top:2px">Người gửi: ${esc(t.requesterName)}</div>` : ""}
          </td>
          <td>
            <span class="badge ${pMeta.cls}">${esc(pMeta.label)}</span>
            ${t.processDetail ? `<div class="pdetail">${esc(t.processDetail)}</div>` : ""}
          </td>
          <td><span class="badge ${statusBadge(t.status)}">${esc(t.status || "-")}</span></td>
          <td class="mono muted">${esc(t.dueBy || "-")}</td>
          <td style="text-align:right;white-space:nowrap">
            <button type="button" class="btn btn-sm btn-ghost tq-single" data-code="${esc(code)}" ${locked ? "disabled" : ""}>Xử lý</button>
          </td>
        </tr>`;
      }).join("");
    }

    // Segmented pagination & header Xem tiếp button
    renderPager(totalPages);
    const loadMoreBtn = document.getElementById("tq-load-more");
    loadMoreBtn.style.display = state.hasMore ? "inline-flex" : "none";
    loadMoreBtn.disabled = state.loadMoreSent || state.sending;

    // Footer selection counts across ALL pages
    const validSelected = Array.from(state.selected);
    const selCount = validSelected.length;
    document.getElementById("tq-selection-info").textContent =
      selCount > 0 ? `Đã chọn ${selCount} ticket: ${validSelected.map((c) => "#" + c).join(", ")}` : "Đã chọn 0 ticket";
    document.getElementById("tq-process").disabled = selCount === 0 || state.sending;
    document.getElementById("tq-clear").disabled = selCount === 0 || state.sending;

    // Select-all applies ONLY to unlocked rows on the current page
    const selectableVisible = visible.filter((t) => !isRowLocked(t));
    const selAllEl = document.getElementById("tq-select-all");
    selAllEl.disabled = selectableVisible.length === 0 || state.sending;
    selAllEl.checked = selectableVisible.length > 0 && selectableVisible.every((t) => state.selected.has(normCode(t.code || t.id)));

    tbody.querySelectorAll(".tq-row-chk").forEach((el) => {
      el.addEventListener("change", (ev) => {
        const c = ev.target.getAttribute("data-code");
        if (ev.target.checked) state.selected.add(c);
        else state.selected.delete(c);
        render();
      });
    });
    tbody.querySelectorAll(".tq-open").forEach((el) => {
      el.addEventListener("click", () => openLink(el.getAttribute("data-url")));
    });
    tbody.querySelectorAll(".tq-single").forEach((el) => {
      el.addEventListener("click", async () => {
        if (state.sending) return;
        const c = el.getAttribute("data-code");
        await dispatchCodes([c], `xử lý ticket #${c}`);
      });
    });
  }

  async function dispatchCodes(codes, messageText) {
    if (!codes.length || state.sending) return;
    state.sending = true;
    render();

    const selMap = { action: "qtns_xu_ly" };
    codes.forEach((c) => { selMap["sel" + c] = c; });
    await updateModelContext(
      `Technician đã chọn ${codes.length} ticket từ giao diện: ${codes.map((c) => "#" + c).join(", ")}`,
      selMap
    );
    const ok = await sendMessage(messageText);
    state.sending = false;
    if (ok) {
      codes.forEach((c) => {
        state.inFlightCodes.add(c);
        state.selected.delete(c);
      });
      showToast(`Đã gửi yêu cầu xử lý ${codes.length} ticket.`);
    }
    render();
  }

  function applyData(data) {
    if (!data || typeof data !== "object") return;
    if (data.title) state.title = data.title;
    if (Array.isArray(data.tickets)) {
      state.tickets = data.tickets;
      state.selected.clear();
      state.inFlightCodes.clear();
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
    state.query = ev.target.value;
    state.currentPage = 1;
    render();
  });

  document.querySelectorAll("#tq-filters .pill").forEach((btn) => {
    btn.addEventListener("click", () => {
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
      if (isRowLocked(t)) return;
      const c = normCode(t.code || t.id);
      if (ev.target.checked) state.selected.add(c);
      else state.selected.delete(c);
    });
    render();
  });

  document.getElementById("tq-load-more").addEventListener("click", async () => {
    if (state.loadMoreSent || state.sending) return;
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
    const codes = Array.from(state.selected);
    await dispatchCodes(codes, `xử lý các ticket đã chọn: ${codes.map((c) => "#" + c).join(", ")}`);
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
