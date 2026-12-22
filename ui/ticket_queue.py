"""ui://ilvg/ticket-queue.html — Interactive ILVG SDP Ticket Queue & Batch Selector."""

from .shared import build_mcp_app_html

_CSS = """
.row-urgent { border-left: 3px solid var(--err-fg); }
.subj { font-weight: 600; color: var(--text); }
.desc { font-size: 11.5px; color: var(--text-muted); margin-top: 2px; max-width: 420px; }
.chk { width: 15px; height: 15px; cursor: pointer; accent-color: var(--accent); }
"""

_BODY = """
<div class="header">
  <div>
    <h1 class="header-title" id="tq-title">Danh sách ticket ILVG đang mở</h1>
    <p class="header-sub" id="tq-sub">Đang chờ dữ liệu từ agent...</p>
  </div>
  <div class="header-actions">
    <button type="button" class="btn btn-sm" id="btn-display-mode" onclick="ILVGMcpApp.toggleDisplayMode()">Toàn màn hình</button>
  </div>
</div>

<div class="kpi-row" id="tq-kpis"></div>

<div class="toolbar">
  <input type="search" id="tq-search" class="input input-search" placeholder="Tìm theo mã, tiêu đề, mô tả, người gửi..." />
  <div class="pill-group" id="tq-filters">
    <button type="button" class="pill active" data-filter="all">Tất cả</button>
    <button type="button" class="pill" data-filter="urgent">Quá hạn / Major</button>
    <button type="button" class="pill" data-filter="open">Open</button>
    <button type="button" class="pill" data-filter="in progress">In Progress</button>
    <button type="button" class="pill" data-filter="on hold">On Hold</button>
  </div>
</div>

<div class="table-wrap">
  <table>
    <thead>
      <tr>
        <th style="width:32px"><input type="checkbox" id="tq-select-all" class="chk" title="Chọn tất cả dòng đang hiện" /></th>
        <th>Mã</th>
        <th>Tiêu đề &amp; Mô tả</th>
        <th>Trạng thái</th>
        <th>Hạn xử lý</th>
        <th style="text-align:right">Thao tác</th>
      </tr>
    </thead>
    <tbody id="tq-tbody">
      <tr><td colspan="6" class="empty">Chưa có ticket nào.</td></tr>
    </tbody>
  </table>
</div>

<div class="footer-bar">
  <span class="footer-meta" id="tq-selection-info">Đã chọn 0 ticket</span>
  <div class="btn-row">
    <button type="button" class="btn btn-sm" id="tq-clear" disabled>Bỏ chọn</button>
    <button type="button" class="btn btn-primary" id="tq-process" disabled>Xử lý các ticket đã chọn</button>
  </div>
</div>
"""

_JS = """
(function () {
  const { esc, sdpTicketUrl, openLink, sendMessage, updateModelContext, showToast, setErrors } = window.ILVGMcpApp;
  let state = {
    title: "Danh sách ticket ILVG đang mở",
    tickets: [],
    maxVisible: 15,
    sdpBaseUrl: "",
    systemError: "",
    filter: "all",
    query: "",
    selected: new Set(),
  };

  function statusBadge(st) {
    const s = String(st || "").toLowerCase();
    if (s === "open") return "badge-info";
    if (s === "in progress") return "badge-warn";
    if (s === "on hold") return "badge-neutral";
    return "badge-neutral";
  }

  function filtered() {
    const q = state.query.trim().toLowerCase();
    return state.tickets.filter((t) => {
      const st = String(t.status || "").toLowerCase();
      if (state.filter === "urgent" && !t.isOverdue && !t.isMajorIncident) return false;
      if (state.filter !== "all" && state.filter !== "urgent" && st !== state.filter) return false;
      if (q) {
        const hay = [t.code, t.subject, t.description, t.requesterName, t.category].join(" ").toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }

  function render() {
    document.getElementById("tq-title").textContent = state.title;
    setErrors(state.systemError ? [state.systemError] : []);
    const all = state.tickets;
    const urgent = all.filter((t) => t.isOverdue || t.isMajorIncident).length;
    const openC = all.filter((t) => String(t.status || "").toLowerCase() === "open").length;
    const holdC = all.filter((t) => String(t.status || "").toLowerCase() === "on hold").length;

    const list = filtered();
    const visible = list.slice(0, state.maxVisible);
    const hidden = Math.max(0, list.length - visible.length);

    document.getElementById("tq-sub").textContent =
      `Hiển thị ${visible.length}/${list.length} ticket (tối đa ${state.maxVisible} dòng/lần)` +
      (hidden > 0 ? ` · còn ${hidden} ticket` : "");

    document.getElementById("tq-kpis").innerHTML =
      `<div class="kpi info"><div class="kpi-label">Tổng đang mở</div><div class="kpi-value">${all.length}</div></div>` +
      `<div class="kpi err"><div class="kpi-label">Quá hạn / Major</div><div class="kpi-value">${urgent}</div></div>` +
      `<div class="kpi"><div class="kpi-label">Open</div><div class="kpi-value">${openC}</div></div>` +
      `<div class="kpi warn"><div class="kpi-label">On Hold</div><div class="kpi-value">${holdC}</div></div>`;

    const tbody = document.getElementById("tq-tbody");
    if (!visible.length) {
      const msg = state.systemError
        ? "Không tải được danh sách ticket. Rê chuột vào biểu tượng cảnh báo góc trên phải để xem chi tiết lỗi."
        : "Không có ticket phù hợp bộ lọc.";
      tbody.innerHTML = `<tr><td colspan="6" class="empty">${msg}</td></tr>`;
    } else {
      tbody.innerHTML = visible.map((t) => {
        const code = String(t.code || t.id || "");
        const isSel = state.selected.has(code);
        const isUrg = Boolean(t.isOverdue || t.isMajorIncident);
        const url = sdpTicketUrl(t.id, state.sdpBaseUrl);
        const desc = String(t.description || "").slice(0, 96);
        const flags = [];
        if (t.isOverdue) flags.push(`<span class="badge badge-err">Quá hạn</span>`);
        if (t.isMajorIncident) flags.push(`<span class="badge badge-err">Major</span>`);
        return `<tr class="${isSel ? "selected" : ""} ${isUrg ? "row-urgent" : ""}">
          <td><input type="checkbox" class="chk tq-row-chk" data-code="${esc(code)}" ${isSel ? "checked" : ""} /></td>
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
          <td><span class="badge ${statusBadge(t.status)}">${esc(t.status || "-")}</span></td>
          <td class="mono muted">${esc(t.dueBy || "-")}</td>
          <td style="text-align:right;white-space:nowrap">
            <button type="button" class="btn btn-sm btn-ghost tq-single" data-code="${esc(code)}">Xử lý</button>
          </td>
        </tr>`;
      }).join("");
    }

    const selCount = state.selected.size;
    document.getElementById("tq-selection-info").textContent =
      selCount > 0 ? `Đã chọn ${selCount} ticket: ${Array.from(state.selected).map((c) => "#" + c).join(", ")}` : "Đã chọn 0 ticket";
    document.getElementById("tq-process").disabled = selCount === 0;
    document.getElementById("tq-clear").disabled = selCount === 0;
    const allVisSelected = visible.length > 0 && visible.every((t) => state.selected.has(String(t.code || t.id || "")));
    document.getElementById("tq-select-all").checked = allVisSelected;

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
        const c = el.getAttribute("data-code");
        await updateModelContext(`Technician chọn xử lý ticket #${c}.`, { action: "qtns_xu_ly", selectedCodes: [c] });
        await sendMessage(`xử lý ticket #${c}`);
      });
    });
  }

  function applyData(data) {
    if (!data || typeof data !== "object") return;
    if (data.title) state.title = data.title;
    if (Array.isArray(data.tickets)) state.tickets = data.tickets;
    if (data.maxVisible) state.maxVisible = Number(data.maxVisible) || 15;
    if (data.sdpBaseUrl) state.sdpBaseUrl = data.sdpBaseUrl;
    if (data.systemError !== undefined) state.systemError = String(data.systemError || "");
    render();
  }

  document.getElementById("tq-search").addEventListener("input", (ev) => {
    state.query = ev.target.value;
    render();
  });

  document.querySelectorAll("#tq-filters .pill").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("#tq-filters .pill").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.filter = btn.getAttribute("data-filter") || "all";
      render();
    });
  });

  document.getElementById("tq-select-all").addEventListener("change", (ev) => {
    const visible = filtered().slice(0, state.maxVisible);
    visible.forEach((t) => {
      const c = String(t.code || t.id || "");
      if (ev.target.checked) state.selected.add(c);
      else state.selected.delete(c);
    });
    render();
  });

  document.getElementById("tq-clear").addEventListener("click", () => {
    state.selected.clear();
    render();
  });

  document.getElementById("tq-process").addEventListener("click", async () => {
    const codes = Array.from(state.selected);
    if (!codes.length) return;
    const selMap = { action: "qtns_xu_ly" };
    codes.forEach((c) => { selMap["sel" + c] = c; });
    await updateModelContext(
      `Technician đã chọn ${codes.length} ticket từ giao diện: ${codes.map((c) => "#" + c).join(", ")}`,
      selMap
    );
    const ok = await sendMessage(`xử lý các ticket đã chọn: ${codes.map((c) => "#" + c).join(", ")}`);
    if (ok) showToast(`Đã gửi yêu cầu xử lý ${codes.length} ticket.`);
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
