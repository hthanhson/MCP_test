"""ui://ilvg/status-dashboard.html — ILVG Batch Execution Result & Health Dashboard."""

from .shared import build_mcp_app_html

_CSS = """
.host-pill { font-size: 11px; color: var(--text-subtle); }
.mail-box {
  margin-top: 6px;
  padding: 8px 10px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border);
  background: var(--bg-subtle);
  white-space: pre-wrap;
  font-size: 12px;
  line-height: 1.45;
  display: none;
}
.mail-box.open { display: block; }
"""

_BODY = """
<div class="header">
  <div>
    <h1 class="header-title" id="sd-title">Kết quả xử lý ILVG</h1>
    <p class="header-sub" id="sd-sub">Đang chờ dữ liệu kết quả...</p>
  </div>
  <div class="header-actions">
    <button type="button" class="btn btn-sm" id="sd-check-templates">Kiểm tra giao diện</button>
    <button type="button" class="btn btn-sm" id="btn-display-mode" onclick="ILVGMcpApp.toggleDisplayMode()">Toàn màn hình</button>
  </div>
</div>

<div class="kpi-row" id="sd-kpis"></div>

<div class="toolbar">
  <div class="pill-group" id="sd-filters">
    <button type="button" class="pill active" data-f="all">Tất cả</button>
    <button type="button" class="pill" data-f="ok">Thành công</button>
    <button type="button" class="pill" data-f="mail">Đã gửi mail</button>
    <button type="button" class="pill" data-f="review">Cần bạn xem</button>
    <button type="button" class="pill" data-f="err">Lỗi</button>
  </div>
</div>

<div class="table-wrap">
  <table>
    <thead>
      <tr>
        <th>Mã</th>
        <th>Hành động</th>
        <th>Kết quả</th>
        <th>Chi tiết</th>
      </tr>
    </thead>
    <tbody id="sd-tbody"><tr><td colspan="4" class="empty">Chưa có kết quả.</td></tr></tbody>
  </table>
</div>

<div id="sd-templates-box"></div>

<div class="footer-bar">
  <span class="host-pill" id="sd-host-info">Host: đang kết nối...</span>
  <div class="btn-row">
    <button type="button" class="btn btn-sm" id="sd-refresh-list">Liệt kê lại ticket ILVG</button>
  </div>
</div>
"""

_JS = """
(function () {
  const { esc, sdpTicketUrl, openLink, callTool, sendMessage, showToast, setErrors } = window.ILVGMcpApp;
  const STATUS_META = {
    DA_GAN: { label: "Đã gán", cls: "badge-ok", group: "ok" },
    DA_HUY: { label: "Đã hủy", cls: "badge-ok", group: "ok" },
    DA_MO_KHOA: { label: "Đã mở khóa", cls: "badge-ok", group: "ok" },
    DA_CAP_NHAT: { label: "Đã cập nhật", cls: "badge-ok", group: "ok" },
    DA_TAO: { label: "Đã tạo", cls: "badge-ok", group: "ok" },
    KHONG_CAN_CAP: { label: "Không cần cấp", cls: "badge-info", group: "ok" },
    DA_GUI_MAIL: { label: "Đã gửi mail", cls: "badge-info", group: "mail" },
    DA_GHI_NOTE: { label: "Đã ghi note", cls: "badge-info", group: "mail" },
    CAN_BAN_XEM: { label: "Cần bạn xem", cls: "badge-warn", group: "review" },
    LOI: { label: "Lỗi", cls: "badge-err", group: "err" },
  };
  let state = { title: "Kết quả xử lý ILVG", summary: "", sdpBaseUrl: "", systemError: "", results: [], filter: "all", openMails: new Set() };

  function render() {
    document.getElementById("sd-title").textContent = state.title;
    document.getElementById("sd-sub").textContent = state.summary || `Tổng ${state.results.length} mục đã xử lý`;
    const iconErrs = [];
    if (state.systemError) iconErrs.push(state.systemError);
    state.results.forEach((r) => {
      if (r.status === "LOI") iconErrs.push(`#${r.ticketCode || "?"}: ${r.detail || "Lỗi xử lý."}`);
    });
    setErrors(iconErrs);

    const c = { ok: 0, mail: 0, review: 0, err: 0 };
    state.results.forEach((r) => {
      const m = STATUS_META[r.status] || { group: "review" };
      c[m.group] = (c[m.group] || 0) + 1;
    });
    document.getElementById("sd-kpis").innerHTML =
      `<div class="kpi ok"><div class="kpi-label">Thành công</div><div class="kpi-value">${c.ok}</div></div>` +
      `<div class="kpi info"><div class="kpi-label">Đã gửi mail</div><div class="kpi-value">${c.mail}</div></div>` +
      `<div class="kpi warn"><div class="kpi-label">Cần bạn xem</div><div class="kpi-value">${c.review}</div></div>` +
      `<div class="kpi err"><div class="kpi-label">Lỗi</div><div class="kpi-value">${c.err}</div></div>`;

    const list = state.results
      .map((r, idx) => ({ r, idx }))
      .filter(({ r }) => {
        if (state.filter === "all") return true;
        const m = STATUS_META[r.status] || { group: "review" };
        return m.group === state.filter;
      });
    const tbody = document.getElementById("sd-tbody");
    if (!list.length) {
      const msg = state.systemError
        ? "Không có kết quả hiển thị. Rê chuột vào biểu tượng cảnh báo góc trên phải để xem chi tiết lỗi."
        : "Không có dòng nào ở nhóm trạng thái này.";
      tbody.innerHTML = `<tr><td colspan="4" class="empty">${msg}</td></tr>`;
      return;
    }
    tbody.innerHTML = list.map(({ r, idx }) => {
      const m = STATUS_META[r.status] || { label: r.status || "-", cls: "badge-neutral" };
      const url = sdpTicketUrl(r.ticketId, state.sdpBaseUrl);
      const hasMail = Boolean(String(r.mailBody || "").trim());
      const isOpen = state.openMails.has(idx);
      return `<tr>
        <td>${url
          ? `<button type="button" class="link-btn sd-open" data-url="${esc(url)}">#${esc(r.ticketCode)}</button>`
          : `<strong>#${esc(r.ticketCode)}</strong>`}
          ${r.requestId ? `<div class="mono muted" style="font-size:11px">${esc(r.requestId)}</div>` : ""}
        </td>
        <td>${esc(r.action || "-")}</td>
        <td><span class="badge ${m.cls}">${esc(m.label)}</span></td>
        <td>
          <div>${esc(r.detail || "")}</div>
          ${r.notes ? `<div class="muted" style="font-size:11.5px;margin-top:2px">${esc(r.notes)}</div>` : ""}
          ${hasMail ? `<div style="margin-top:5px">
            <button type="button" class="btn btn-sm btn-ghost sd-mail-toggle" data-idx="${idx}">${isOpen ? "Ẩn mail đã gửi" : "Xem lại mail"}</button>
            <div class="mail-box ${isOpen ? "open" : ""}">${esc(r.mailBody)}</div>
          </div>` : ""}
        </td>
      </tr>`;
    }).join("");

    tbody.querySelectorAll(".sd-open").forEach((el) => {
      el.addEventListener("click", () => openLink(el.getAttribute("data-url")));
    });
    tbody.querySelectorAll(".sd-mail-toggle").forEach((el) => {
      el.addEventListener("click", () => {
        const idx = Number(el.getAttribute("data-idx"));
        if (state.openMails.has(idx)) state.openMails.delete(idx);
        else state.openMails.add(idx);
        render();
      });
    });
  }

  function updateHostInfo(ctx) {
    if (!ctx) return;
    document.getElementById("sd-host-info").textContent =
      `Theme: ${ctx.theme || "auto"} · Locale: ${ctx.locale || "vi-VN"} · Mode: ${ctx.displayMode || "inline"}`;
  }

  document.querySelectorAll("#sd-filters .pill").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("#sd-filters .pill").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.filter = btn.dataset.f || "all";
      render();
    });
  });

  document.getElementById("sd-check-templates").addEventListener("click", async () => {
    try {
      const res = await callTool("ilvg_list_templates", {});
      const list = (res && res.templates) || [];
      document.getElementById("sd-templates-box").innerHTML =
        `<div class="banner banner-info"><strong>Giao diện MCP App đang hoạt động (${list.length}):</strong>` +
        list.map((t) => `<div>• <strong>${esc(t.label)}</strong> — <span class="mono">${esc(t.uri)}</span></div>`).join("") +
        `</div>`;
    } catch (_e) {
      showToast("Không kiểm tra được danh sách giao diện.", true);
    }
  });

  document.getElementById("sd-refresh-list").addEventListener("click", () => {
    sendMessage("Liệt kê danh sách ticket ILVG đang mở");
  });

  window.ILVGMcpApp.init({
    appName: "ilvg-status-dashboard",
    onContextChange: updateHostInfo,
    onToolInput: (args) => { if (args && typeof args === "object") { Object.assign(state, args); if (args.systemError !== undefined) state.systemError = String(args.systemError || ""); state.openMails.clear(); render(); } },
    onToolResult: (data) => { if (data && typeof data === "object") { Object.assign(state, data); if (data.systemError !== undefined) state.systemError = String(data.systemError || ""); state.openMails.clear(); render(); } },
  });
})();
"""


def render_status_dashboard() -> str:
    return build_mcp_app_html("Báo cáo kết quả ILVG", _BODY, _CSS, _JS)
