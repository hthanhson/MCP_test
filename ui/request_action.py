"""ui://ilvg/request-action.html — ILVG Request Cancel/Update & Attendance Unlock Preview."""

from .shared import build_mcp_app_html

_CSS = """
.cell-input { width: 100%; min-width: 72px; }
.cell-input-sm { width: 82px; }
.row-blocked { background: var(--err-bg) !important; }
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

_JS = """
(function () {
  const { esc, sdpTicketUrl, openLink, callTool, sendMessage, updateModelContext, showToast, setErrors } = window.ILVGMcpApp;
  let state = {
    mode: "cap_nhat_yeu_cau",
    ticketCode: "",
    ticketId: "",
    summary: "",
    sdpBaseUrl: "",
    systemError: "",
    requests: [],
    requestTypeLabels: {},
    validation: { valid: false, errors: [], warnings: [] },
  };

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
    document.getElementById("ra-confirm").disabled = Boolean(state.systemError) || errs.length > 0 || state.requests.length === 0;
    document.getElementById("ra-hint").textContent = allErrs.length
      ? `${allErrs.length} lỗi — rê chuột vào icon cảnh báo góc trên phải để xem`
      : `${state.requests.length} dòng hợp lệ`;
  }

  function renderTable() {
    const isUnlock = state.mode === "mo_khoa_cong";
    document.getElementById("ra-title").textContent = isUnlock
      ? "Mở khóa giải trình công ILVG"
      : "Cập nhật / Hủy yêu cầu ILVG";

    const tkSpan = document.getElementById("ra-ticket-link");
    if (state.ticketCode) {
      const url = sdpTicketUrl(state.ticketId, state.sdpBaseUrl);
      tkSpan.innerHTML = url
        ? `<button type="button" class="btn btn-sm btn-ghost" id="ra-open-tk">#${esc(state.ticketCode)} ↗</button>`
        : `<span class="badge badge-neutral">#${esc(state.ticketCode)}</span>`;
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

    if (isUnlock) {
      thead.innerHTML = `<tr><th>Mã yêu cầu</th><th>Thao tác</th><th>Trạng thái hiện tại</th><th>Ghi chú</th></tr>`;
      tbody.innerHTML = state.requests.map((r) => `<tr>
        <td class="mono"><strong>${esc(r.requestId)}</strong></td>
        <td><span class="badge badge-info">Mở khóa công</span></td>
        <td>${esc(r.currentStatus || "Đã khóa công")}</td>
        <td class="muted">${esc(r.warning || "-")}</td>
      </tr>`).join("");
    } else {
      thead.innerHTML = `<tr>
        <th>Mã yêu cầu</th>
        <th>Loại đơn (mã)</th>
        <th>Thao tác</th>
        <th>Trạng thái mới</th>
        <th>Ngày mới (YYYYMMDD)</th>
        <th>Giờ mới (HHMMSS)</th>
      </tr>`;
      tbody.innerHTML = state.requests.map((r, i) => {
        const typeVal = r.requestTypeId === undefined || r.requestTypeId === null ? "" : String(r.requestTypeId);
        const stVal = r.newProcessStatusId === undefined || r.newProcessStatusId === null ? "" : String(r.newProcessStatusId);
        const isUnknownType = typeVal === "" || typeVal === "?";
        const isBlocked = [1, 8, 9, 14, 15, 16, 20, 21, 22, 23, 24, 25].includes(Number(typeVal));
        const typeName = state.requestTypeLabels[typeVal] || r.requestTypeName || "";
        return `<tr class="${isBlocked ? "row-blocked" : ""}">
          <td>
            <div class="mono"><strong>${esc(r.requestId)}</strong></div>
            ${r.currentStatus ? `<div class="muted" style="font-size:11px">Hiện tại: ${esc(r.currentStatus)}</div>` : ""}
          </td>
          <td>
            <input type="text" class="input input-sm cell-input-sm ra-field" data-idx="${i}" data-key="requestTypeId" value="${esc(typeVal)}" placeholder="vd: 2" style="${isUnknownType ? "border-color:var(--warn-fg)" : ""}" />
            ${typeName ? `<div class="muted" style="font-size:11px;margin-top:2px;max-width:170px">${esc(typeName)}</div>` : ""}
          </td>
          <td>
            <select class="select input-sm ra-field" data-idx="${i}" data-key="action">
              <option value="Hủy" ${String(r.action || "Hủy").startsWith("H") ? "selected" : ""}>Hủy</option>
              <option value="Cập nhật" ${!String(r.action || "Hủy").startsWith("H") ? "selected" : ""}>Cập nhật</option>
            </select>
          </td>
          <td>
            <input type="text" class="input input-sm cell-input-sm ra-field" data-idx="${i}" data-key="newProcessStatusId" value="${esc(stVal)}" placeholder="4=Hủy" />
            ${r.newStatusLabel ? `<div class="muted" style="font-size:11px;margin-top:2px">${esc(r.newStatusLabel)}</div>` : ""}
          </td>
          <td>
            <div style="display:flex;gap:4px">
              <input type="text" class="input input-sm cell-input-sm ra-field" data-idx="${i}" data-key="startDate" value="${esc(r.startDate || "")}" placeholder="Từ" />
              <input type="text" class="input input-sm cell-input-sm ra-field" data-idx="${i}" data-key="endDate" value="${esc(r.endDate || "")}" placeholder="Đến" />
            </div>
          </td>
          <td>
            <div style="display:flex;gap:4px">
              <input type="text" class="input input-sm cell-input-sm ra-field" data-idx="${i}" data-key="startTime" value="${esc(r.startTime || "")}" placeholder="Từ" />
              <input type="text" class="input input-sm cell-input-sm ra-field" data-idx="${i}" data-key="endTime" value="${esc(r.endTime || "")}" placeholder="Đến" />
            </div>
          </td>
        </tr>`;
      }).join("");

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
    if (Array.isArray(data.requests)) state.requests = data.requests.map((r) => Object.assign({}, r));
    if (data.requestTypeLabels) state.requestTypeLabels = data.requestTypeLabels;
    if (data.validation) state.validation = data.validation;
    renderTable();
  }

  document.getElementById("ra-validate").addEventListener("click", runValidation);

  document.getElementById("ra-confirm").addEventListener("click", async () => {
    await runValidation();
    if (!state.validation || !state.validation.valid) return;
    const isUnlock = state.mode === "mo_khoa_cong";
    const summaryRows = state.requests.map((r) => {
      if (isUnlock) return `mở khóa công đơn ${r.requestId}`;
      const dates = (r.startDate || r.endDate) ? `, ngày ${r.startDate || "-"} → ${r.endDate || "-"}` : "";
      const times = (r.startTime || r.endTime) ? `, giờ ${r.startTime || "-"} → ${r.endTime || "-"}` : "";
      return `${r.action || "Hủy"} đơn ${r.requestId} (loại ${r.requestTypeId}, trạng thái ${r.newProcessStatusId}${dates}${times})`;
    });
    await updateModelContext(
      `Technician đã xác nhận ${isUnlock ? "mở khóa công" : "cập nhật/hủy yêu cầu ILVG"}` +
        (state.ticketCode ? ` cho ticket #${state.ticketCode}` : ""),
      { confirmed: true, mode: state.mode, ticketCode: state.ticketCode, requests: state.requests }
    );
    await sendMessage(
      `Đồng ý thực hiện${state.ticketCode ? ` cho ticket #${state.ticketCode}` : ""}: ${summaryRows.join("; ")}.`
    );
  });

  document.getElementById("ra-cancel").addEventListener("click", async () => {
    await sendMessage("Chưa thực hiện thao tác yêu cầu ILVG này, mình muốn xem lại.");
  });

  window.ILVGMcpApp.init({
    appName: "ilvg-request-action",
    onToolInput: (args) => { if (args && typeof args === "object") applyData(args); },
    onToolResult: (data) => applyData(data),
  });
})();
"""


def render_request_action() -> str:
    return build_mcp_app_html("Xử lý yêu cầu ILVG", _BODY, _CSS, _JS)
