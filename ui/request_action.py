"""ui://ilvg/request-action.html — ILVG Request Cancel/Update & Attendance Unlock Preview."""

from .shared import build_mcp_app_html

_CSS = """
.cell-input-sm { width: 82px; }
.row-blocked { background: var(--err-bg) !important; }
.group-banner td {
  background: var(--bg-subtle) !important;
  font-weight: 600;
  font-size: 12px;
  color: var(--text);
  padding: 6px 10px;
}
"""

_BODY = """
<div class="header">
  <div>
    <h1 class="header-title" id="ra-title">Xử lý yêu cầu ILVG</h1>
    <p class="header-sub" id="ra-sub">Kiểm tra mã yêu cầu, loại đơn và thời gian mới trước khi xác nhận.</p>
  </div>
  <div class="header-actions">
    <span id="ra-ticket-link"></span>
    <button type="button" class="btn btn-sm" id="btn-display-mode" onclick="ILVGMcpApp.toggleDisplayMode()">Toàn màn hình</button>
  </div>
</div>

<div id="ra-req-line" class="banner banner-info" style="display:none"></div>
<div id="ra-validation-box"></div>

<div class="table-wrap">
  <table>
    <thead id="ra-thead"></thead>
    <tbody id="ra-tbody"><tr><td colspan="6" class="empty">Đang chờ dữ liệu...</td></tr></tbody>
  </table>
</div>

<div class="footer-bar">
  <span class="footer-meta" id="ra-hint">Chưa kiểm tra hợp lệ</span>
  <div class="btn-row">
    <button type="button" class="btn btn-sm" id="ra-validate">Kiểm tra lại</button>
    <button type="button" class="btn" id="ra-cancel">Hủy bỏ</button>
    <button type="button" class="btn btn-primary" id="ra-confirm" disabled>Xác nhận thực hiện</button>
  </div>
</div>
"""

_JS = r"""
(function () {
  const { esc, sdpTicketUrl, openLink, callTool, sendMessage, updateModelContext, showToast, setErrors, setupQuickMailScreen } = window.ILVGMcpApp;
  const quickMail = setupQuickMailScreen();
  let state = {
    mode: "cap_nhat_yeu_cau",
    ticketCode: "",
    ticketId: "",
    summary: "",
    sdpBaseUrl: "",
    systemError: "",
    mailTargets: [],
    requests: [],
    requestTypeLabels: {},
    validation: { valid: false, errors: [], warnings: [] },
    submitted: false,
    sending: false,
  };

  function syncMailTargets() {
    if (Array.isArray(state.mailTargets) && state.mailTargets.length) {
      quickMail.setTargets(state.mailTargets);
      return;
    }
    const perRow = state.requests
      .map((r) => normCode(r.ticketCode))
      .filter(Boolean);
    if (perRow.length) {
      quickMail.setTargets(perRow.map((ticketCode) => ({ ticketCode })));
      return;
    }
    const top = normCode(state.ticketCode);
    quickMail.setTargets(top ? [{ ticketCode: top }] : []);
  }

  function normCode(raw) {
    return String(raw || "").trim().replace(/^#+/, "");
  }

  function rowTicketCode(r) {
    return normCode(r.ticketCode || state.ticketCode);
  }

  function rowTicketId(r) {
    return String(r.ticketId || (r.ticketCode ? "" : state.ticketId) || "").trim();
  }

  function hasPerRowTicket() {
    return state.requests.some((r) => Boolean(normCode(r.ticketCode)));
  }

  function renderValidation() {
    const box = document.getElementById("ra-validation-box");
    const parts = [];
    const errs = (state.validation && state.validation.errors) || [];
    const warns = (state.validation && state.validation.warnings) || [];
    const allErrs = [];
    if (state.systemError) allErrs.push(state.systemError);
    errs.forEach((e) => allErrs.push(e));
    setErrors(allErrs);
    if (errs.length) {
      parts.push(`<div class="banner banner-err"><strong>Chưa thể xác nhận:</strong>${errs.map((e) => `<div>• ${esc(e)}</div>`).join("")}</div>`);
    }
    if (warns.length) {
      parts.push(`<div class="banner banner-warn"><strong>Lưu ý:</strong>${warns.map((w) => `<div>• ${esc(w)}</div>`).join("")}</div>`);
    }
    if (!errs.length && !state.systemError && state.requests.length) {
      parts.push(`<div class="banner banner-ok">Đã kiểm tra: tất cả dòng hợp lệ, sẵn sàng để bạn xác nhận.</div>`);
    }
    box.innerHTML = parts.join("");
    document.getElementById("ra-confirm").disabled =
      state.submitted || state.sending || Boolean(state.systemError) || errs.length > 0 || state.requests.length === 0;
    document.getElementById("ra-cancel").disabled = state.submitted || state.sending;
    document.getElementById("ra-validate").disabled = state.submitted || state.sending;
    document.getElementById("ra-hint").textContent = state.submitted
      ? "Đã gửi xác nhận"
      : (allErrs.length
          ? `${allErrs.length} lỗi — rê chuột vào icon cảnh báo góc trên phải để xem`
          : `${state.requests.length} dòng hợp lệ`);
  }

  function buildGroupHeader(tkCode, tkId, colSpan) {
    const url = sdpTicketUrl(tkId, state.sdpBaseUrl);
    const link = url
      ? `<button type="button" class="link-btn ra-tk-open" data-url="${esc(url)}">#${esc(tkCode)}</button>`
      : `#${esc(tkCode)}`;
    return `<tr class="group-banner"><td colspan="${colSpan}">Ticket ${link}</td></tr>`;
  }

  function renderTable() {
    const isUnlock = state.mode === "mo_khoa_cong";
    const grouped = hasPerRowTicket();
    document.getElementById("ra-title").textContent = isUnlock
      ? "Mở khóa giải trình công ILVG"
      : "Cập nhật / Hủy yêu cầu ILVG";

    const tkSpan = document.getElementById("ra-ticket-link");
    if (!grouped && state.ticketCode) {
      const code = normCode(state.ticketCode);
      const url = sdpTicketUrl(state.ticketId, state.sdpBaseUrl);
      tkSpan.innerHTML = url
        ? `<button type="button" class="btn btn-sm btn-ghost" id="ra-open-tk">#${esc(code)} ↗</button>`
        : `<span class="badge badge-neutral">#${esc(code)}</span>`;
      const ob = document.getElementById("ra-open-tk");
      if (ob) ob.addEventListener("click", () => openLink(url));
    } else {
      tkSpan.innerHTML = "";
    }

    const reqLine = document.getElementById("ra-req-line");
    if (state.summary) {
      reqLine.style.display = "flex";
      reqLine.textContent = "Yêu cầu: " + state.summary;
    } else {
      reqLine.style.display = "none";
    }

    const thead = document.getElementById("ra-thead");
    const tbody = document.getElementById("ra-tbody");

    // Preserve original index while grouping by ticketCode
    const indexed = state.requests.map((r, i) => ({ r, i, tk: rowTicketCode(r), tkId: rowTicketId(r) }));
    const groups = [];
    if (grouped) {
      const map = new Map();
      indexed.forEach((entry) => {
        const key = entry.tk || "(Chưa gắn ticket)";
        if (!map.has(key)) {
          const g = { key, tkId: entry.tkId, items: [] };
          map.set(key, g);
          groups.push(g);
        }
        map.get(key).items.push(entry);
      });
    } else {
      groups.push({ key: "", tkId: "", items: indexed });
    }

    if (isUnlock) {
      thead.innerHTML = `<tr><th>Mã yêu cầu</th><th>Nhân viên</th><th>Thao tác</th><th>Giải trình (từ → đến)</th><th>Trạng thái hiện tại</th><th>Ghi chú</th></tr>`;
      const rowsHtml = [];
      groups.forEach((g) => {
        if (grouped) rowsHtml.push(buildGroupHeader(g.key, g.tkId, 6));
        g.items.forEach(({ r }) => {
          const explain = (r.explainFrom || r.explainTo)
            ? `${esc(r.explainFrom || "-")} → ${esc(r.explainTo || "-")}`
            : "-";
          rowsHtml.push(`<tr>
            <td class="mono"><strong>${esc(r.requestId)}</strong></td>
            <td>${esc(r.employeeName || "-")}</td>
            <td><span class="badge badge-info">Mở khóa công</span></td>
            <td class="mono muted">${explain}</td>
            <td>${esc(r.currentStatus || "Đã khóa công")}</td>
            <td class="muted">${esc(r.warning || "-")}</td>
          </tr>`);
        });
      });
      tbody.innerHTML = rowsHtml.length ? rowsHtml.join("") : `<tr><td colspan="6" class="empty">Chưa có đơn nào.</td></tr>`;
    } else {
      thead.innerHTML = `<tr>
        <th>Mã yêu cầu</th>
        <th>Loại đơn (mã)</th>
        <th>Thao tác</th>
        <th>Trạng thái mới</th>
        <th>Ngày mới (YYYYMMDD)</th>
        <th>Giờ mới (HHMMSS)</th>
      </tr>`;
      const rowsHtml = [];
      groups.forEach((g) => {
        if (grouped) rowsHtml.push(buildGroupHeader(g.key, g.tkId, 6));
        g.items.forEach(({ r, i }) => {
          const typeVal = r.requestTypeId === undefined || r.requestTypeId === null ? "" : String(r.requestTypeId);
          const stVal = r.newProcessStatusId === undefined || r.newProcessStatusId === null ? "" : String(r.newProcessStatusId);
          const isUnknownType = typeVal === "" || typeVal === "?";
          const isBlocked = [1, 8, 9, 14, 15, 16, 20, 21, 22, 23, 24, 25].includes(Number(typeVal));
          const typeName = state.requestTypeLabels[typeVal] || r.requestTypeName || "";
          const dis = state.submitted || state.sending ? "disabled" : "";
          rowsHtml.push(`<tr class="${isBlocked ? "row-blocked" : ""}">
            <td>
              <div class="mono"><strong>${esc(r.requestId)}</strong></div>
              ${r.employeeName ? `<div style="font-size:11.5px;margin-top:2px">${esc(r.employeeName)}</div>` : ""}
              ${r.currentStatus ? `<div class="muted" style="font-size:11px">Hiện tại: ${esc(r.currentStatus)}</div>` : ""}
            </td>
            <td>
              <input type="text" class="input input-sm cell-input-sm ra-field" data-idx="${i}" data-key="requestTypeId" value="${esc(typeVal)}" placeholder="vd: 2" style="${isUnknownType ? "border-color:var(--warn-fg)" : ""}" ${dis} />
              ${typeName ? `<div class="muted" style="font-size:11px;margin-top:2px;max-width:170px">${esc(typeName)}</div>` : ""}
            </td>
            <td>
              <select class="select input-sm ra-field" data-idx="${i}" data-key="action" ${dis}>
                <option value="Hủy" ${String(r.action || "Hủy").startsWith("H") ? "selected" : ""}>Hủy</option>
                <option value="Cập nhật" ${!String(r.action || "Hủy").startsWith("H") ? "selected" : ""}>Cập nhật</option>
              </select>
            </td>
            <td>
              <input type="text" class="input input-sm cell-input-sm ra-field" data-idx="${i}" data-key="newProcessStatusId" value="${esc(stVal)}" placeholder="4=Hủy" ${dis} />
              ${r.newStatusLabel ? `<div class="muted" style="font-size:11px;margin-top:2px">${esc(r.newStatusLabel)}</div>` : ""}
            </td>
            <td>
              <div style="display:flex;gap:4px">
                <input type="text" class="input input-sm cell-input-sm ra-field" data-idx="${i}" data-key="startDate" value="${esc(r.startDate || "")}" placeholder="Từ" ${dis} />
                <input type="text" class="input input-sm cell-input-sm ra-field" data-idx="${i}" data-key="endDate" value="${esc(r.endDate || "")}" placeholder="Đến" ${dis} />
              </div>
            </td>
            <td>
              <div style="display:flex;gap:4px">
                <input type="text" class="input input-sm cell-input-sm ra-field" data-idx="${i}" data-key="startTime" value="${esc(r.startTime || "")}" placeholder="Từ" ${dis} />
                <input type="text" class="input input-sm cell-input-sm ra-field" data-idx="${i}" data-key="endTime" value="${esc(r.endTime || "")}" placeholder="Đến" ${dis} />
              </div>
            </td>
          </tr>`);
        });
      });
      tbody.innerHTML = rowsHtml.length ? rowsHtml.join("") : `<tr><td colspan="6" class="empty">Chưa có đơn nào.</td></tr>`;

      tbody.querySelectorAll(".ra-field").forEach((el) => {
        el.addEventListener("change", (ev) => {
          const idx = Number(ev.target.getAttribute("data-idx"));
          const key = ev.target.getAttribute("data-key");
          state.requests[idx][key] = ev.target.value.trim();
          if (key === "action" && ev.target.value === "Hủy") {
            state.requests[idx].newProcessStatusId = "4";
            state.requests[idx].newStatusLabel = "Đã hủy";
          }
          runValidation();
        });
      });
    }

    tbody.querySelectorAll(".ra-tk-open").forEach((el) => {
      el.addEventListener("click", () => openLink(el.getAttribute("data-url")));
    });
    renderValidation();
  }

  async function runValidation() {
    try {
      const res = await callTool("ilvg_validate_request_action", {
        mode: state.mode,
        requests: state.requests,
      });
      if (res && typeof res === "object") {
        state.validation = res;
        if (Array.isArray(res.rows) && state.mode !== "mo_khoa_cong") {
          res.rows.forEach((nr, i) => {
            if (state.requests[i] && nr.requestTypeName) state.requests[i].requestTypeName = nr.requestTypeName;
            if (state.requests[i] && nr.newStatusLabel) state.requests[i].newStatusLabel = nr.newStatusLabel;
          });
        }
        renderTable();
      }
    } catch (_e) {
      showToast("Không kiểm tra được qua MCP server, vui lòng thử lại.", true);
    }
  }

  function applyData(data) {
    if (!data || typeof data !== "object") return;
    if (data.mode) state.mode = data.mode;
    if (data.ticketCode !== undefined) state.ticketCode = data.ticketCode;
    if (data.ticketId !== undefined) state.ticketId = data.ticketId;
    if (data.summary !== undefined) state.summary = data.summary;
    if (data.sdpBaseUrl) state.sdpBaseUrl = data.sdpBaseUrl;
    if (data.systemError !== undefined) state.systemError = String(data.systemError || "");
    if (Array.isArray(data.mailTargets)) state.mailTargets = data.mailTargets;
    if (Array.isArray(data.requests)) {
      state.requests = data.requests.map((r) => Object.assign({}, r));
      state.submitted = false;
      state.sending = false;
    }
    if (data.requestTypeLabels) state.requestTypeLabels = data.requestTypeLabels;
    if (data.validation) state.validation = data.validation;
    syncMailTargets();
    renderTable();
  }

  document.getElementById("ra-validate").addEventListener("click", runValidation);

  document.getElementById("ra-confirm").addEventListener("click", async () => {
    if (state.submitted || state.sending) return;
    await runValidation();
    if (!state.validation || !state.validation.valid || state.systemError) return;
    state.sending = true;
    renderTable();

    const isUnlock = state.mode === "mo_khoa_cong";
    const summaryRows = state.requests.map((r) => {
      const tk = rowTicketCode(r);
      const tkPart = tk ? `ticket #${tk}, ` : "";
      if (isUnlock) return `mở khóa công đơn ${r.requestId}` + (tk ? ` (ticket #${tk})` : "");
      const dates = (r.startDate || r.endDate) ? `, ngày ${r.startDate || "-"} → ${r.endDate || "-"}` : "";
      const times = (r.startTime || r.endTime) ? `, giờ ${r.startTime || "-"} → ${r.endTime || "-"}` : "";
      return `${r.action || "Hủy"} đơn ${r.requestId} (${tkPart}loại ${r.requestTypeId}, trạng thái ${r.newProcessStatusId}${dates}${times})`;
    });
    await updateModelContext(
      `Technician đã xác nhận ${isUnlock ? "mở khóa công" : "cập nhật/hủy yêu cầu ILVG"}`,
      { confirmed: true, mode: state.mode, ticketCode: normCode(state.ticketCode), requests: state.requests }
    );
    const ok = await sendMessage(`Đồng ý thực hiện: ${summaryRows.join("; ")}.`);
    state.sending = false;
    if (ok) state.submitted = true;
    renderTable();
  });

  document.getElementById("ra-cancel").addEventListener("click", async () => {
    if (state.submitted || state.sending) return;
    state.sending = true;
    renderTable();
    const ok = await sendMessage("Chưa thực hiện thao tác yêu cầu ILVG này, mình muốn xem lại.");
    state.sending = false;
    if (ok) state.submitted = true;
    renderTable();
  });

  window.ILVGMcpApp.init({
    appName: "ilvg-request-action",
    onToolInput: (args) => { if (args && typeof args === "object") applyData(args); },
    onToolResult: (data) => applyData(data),
  });
})();
"""


def render_request_action() -> str:
    return build_mcp_app_html("Xử lý yêu cầu ILVG", _BODY, _CSS, _JS, enable_quick_mail=True)
