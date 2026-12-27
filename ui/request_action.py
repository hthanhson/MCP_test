"""ui://ilvg/request-action.html — ILVG Request Cancel/Update & Attendance Unlock Preview."""

from .shared import build_mcp_app_html

_CSS = """
.cell-input-date { width: 102px; }
.cell-input-time { width: 66px; }
.cell-select-type { width: 196px; max-width: 100%; }
.cell-select-st { width: 150px; max-width: 100%; }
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
    <p class="header-sub" id="ra-sub">Kiểm tra yêu cầu, loại đơn và thời gian mới trước khi xác nhận.</p>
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

  const REQUEST_TYPE_OPTIONS = [
    { value: "2", label: "Đăng ký nghỉ" },
    { value: "3", label: "Công tác / đào tạo" },
    { value: "4", label: "Thay đổi phân ca" },
    { value: "5", label: "Sửa giờ vào - ra" },
    { value: "7", label: "Nghỉ việc / chấm dứt HĐLĐ" },
    { value: "13", label: "Làm thêm giờ (OT)" },
    { value: "17", label: "Thay ảnh đại diện" },
  ];
  const REQUEST_TYPE_OPTION_MAP = {};
  REQUEST_TYPE_OPTIONS.forEach((o) => { REQUEST_TYPE_OPTION_MAP[o.value] = o.label; });

  const STATUS_OPTIONS = [
    { value: "2", label: "Đã duyệt" },
    { value: "4", label: "Đã hủy" },
    { value: "6", label: "Không thành công" },
  ];
  const STATUS_OPTION_MAP = { "2": "Đã duyệt", "4": "Đã hủy", "6": "Không thành công" };

  let state = {
    mode: "cap_nhat_yeu_cau",
    ticketCode: "",
    ticketId: "",
    summary: "",
    sdpBaseUrl: "",
    systemError: "",
    mailTargets: [],
    requests: [],
    statusEditable: [],
    requestTypeLabels: {},
    validation: { valid: false, errors: [], warnings: [] },
    submitted: false,
    sending: false,
  };

  function normCode(raw) {
    return String(raw || "").trim().replace(/^#+/, "");
  }

  function compactToDisplayDate(raw) {
    const s = String(raw || "").trim();
    const m = /^(\d{4})(\d{2})(\d{2})$/.exec(s);
    if (m) return `${m[3]}/${m[2]}/${m[1]}`;
    return s;
  }

  function displayToCompactDate(raw) {
    const s = String(raw || "").trim();
    if (!s) return "";
    const m = /^(\d{2})\/(\d{2})\/(\d{4})$/.exec(s);
    if (m) return `${m[3]}${m[2]}${m[1]}`;
    return s;
  }

  function compactToDisplayTime(raw) {
    const s = String(raw || "").trim();
    const m6 = /^(\d{2})(\d{2})(\d{2})$/.exec(s);
    if (m6) return `${m6[1]}:${m6[2]}`;
    const m4 = /^(\d{2})(\d{2})$/.exec(s);
    if (m4) return `${m4[1]}:${m4[2]}`;
    return s;
  }

  function displayToCompactTime(raw) {
    const s = String(raw || "").trim();
    if (!s) return "";
    const m5 = /^(\d{2}):(\d{2})$/.exec(s);
    if (m5) return `${m5[1]}${m5[2]}00`;
    const m8 = /^(\d{2}):(\d{2}):(\d{2})$/.exec(s);
    if (m8) return `${m8[1]}${m8[2]}${m8[3]}`;
    return s;
  }

  function getRequestTypeLabel(r) {
    const val = r.requestTypeId === undefined || r.requestTypeId === null ? "" : String(r.requestTypeId).trim();
    if (!val || val === "?") return "Chọn loại đơn";
    return REQUEST_TYPE_OPTION_MAP[val] || state.requestTypeLabels[val] || r.requestTypeName || "Loại đơn chưa xác định";
  }

  function getStatusLabel(r) {
    const val = r.newProcessStatusId === undefined || r.newProcessStatusId === null ? "" : String(r.newProcessStatusId).trim();
    if (STATUS_OPTION_MAP[val]) return STATUS_OPTION_MAP[val];
    return String(r.newStatusLabel || "").trim() || "Chưa rõ trạng thái";
  }

  function classifyAction(r) {
    const low = String((r && r.action) || "").trim().toLowerCase();
    if (low === "hủy") return "cancel";
    if (low === "cập nhật") return "update";
    return "unknown";
  }

  function isCancelAction(r) {
    return classifyAction(r) === "cancel";
  }

  function hasAnyUnknownAction() {
    if (state.mode === "mo_khoa_cong") return false;
    return state.requests.some((r) => classifyAction(r) === "unknown");
  }

  function isStatusUnselected(r) {
    const val = r.newProcessStatusId === undefined || r.newProcessStatusId === null ? "" : String(r.newProcessStatusId).trim();
    return val === "" || val === "?";
  }

  function isTypeUnselected(r) {
    const val = r.requestTypeId === undefined || r.requestTypeId === null ? "" : String(r.requestTypeId).trim();
    return val === "" || val === "?";
  }

  function hasAnyUnselectedStatus() {
    if (state.mode === "mo_khoa_cong") return false;
    return state.requests.some((r, i) => Boolean(state.statusEditable[i]) && isStatusUnselected(r));
  }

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

  function rowTicketCode(r) {
    return normCode(r.ticketCode || state.ticketCode);
  }

  function rowTicketId(r) {
    return String(r.ticketId || (r.ticketCode ? "" : state.ticketId) || "").trim();
  }

  function hasPerRowTicket() {
    return state.requests.some((r) => Boolean(normCode(r.ticketCode)));
  }

  function hasAnyUnselectedType() {
    if (state.mode === "mo_khoa_cong") return false;
    return state.requests.some(isTypeUnselected);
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
    if (!errs.length && !state.systemError && !hasAnyUnknownAction() && !hasAnyUnselectedType() && !hasAnyUnselectedStatus() && state.requests.length) {
      parts.push(`<div class="banner banner-ok">Đã kiểm tra: tất cả dòng hợp lệ, sẵn sàng để bạn xác nhận.</div>`);
    }
    box.innerHTML = parts.join("");
    document.getElementById("ra-confirm").disabled =
      state.submitted ||
      state.sending ||
      Boolean(state.systemError) ||
      errs.length > 0 ||
      hasAnyUnknownAction() ||
      hasAnyUnselectedType() ||
      hasAnyUnselectedStatus() ||
      state.requests.length === 0;
    document.getElementById("ra-cancel").disabled = state.submitted || state.sending;
    document.getElementById("ra-validate").disabled = state.submitted || state.sending;
    const missingParts = [];
    if (hasAnyUnknownAction()) missingParts.push("chưa rõ thao tác");
    if (hasAnyUnselectedType()) missingParts.push("chưa chọn loại đơn");
    if (hasAnyUnselectedStatus()) missingParts.push("chưa chọn trạng thái mới");
    const missingLabel = missingParts.length
      ? missingParts.join(", ").replace(/^./, (c) => c.toUpperCase())
      : `${state.requests.length} dòng hợp lệ`;
    document.getElementById("ra-hint").textContent = state.submitted
      ? "Đã gửi xác nhận"
      : (allErrs.length
          ? `${allErrs.length} lỗi — rê chuột vào icon cảnh báo góc trên phải để xem`
          : missingLabel);
  }

  function buildGroupHeader(tkCode, tkId, colSpan) {
    const url = sdpTicketUrl(tkId, state.sdpBaseUrl);
    const link = url
      ? `<button type="button" class="link-btn ra-tk-open" data-url="${esc(url)}">#${esc(tkCode)}</button>`
      : `#${esc(tkCode)}`;
    return `<tr class="group-banner"><td colspan="${colSpan}">Ticket ${link}</td></tr>`;
  }

  function buildTypeSelectHtml(r, i, dis) {
    const typeVal = r.requestTypeId === undefined || r.requestTypeId === null ? "" : String(r.requestTypeId).trim();
    const isUnknown = typeVal === "" || typeVal === "?";
    const opts = [];
    if (isUnknown) {
      opts.push(`<option value="" selected>Chọn loại đơn</option>`);
    }
    let matchedStandard = false;
    REQUEST_TYPE_OPTIONS.forEach((o) => {
      const sel = !isUnknown && typeVal === o.value;
      if (sel) matchedStandard = true;
      opts.push(`<option value="${esc(o.value)}" ${sel ? "selected" : ""}>${esc(o.label)}</option>`);
    });
    if (!isUnknown && !matchedStandard) {
      const otherLabel = state.requestTypeLabels[typeVal] || r.requestTypeName || "Loại đơn chưa xác định";
      opts.push(`<option value="${esc(typeVal)}" selected>${esc(otherLabel)}</option>`);
    }
    return `<select class="select input-sm cell-select-type ra-field" data-idx="${i}" data-key="requestTypeId" style="${isUnknown ? "border-color:var(--warn-fg)" : ""}" ${dis}>${opts.join("")}</select>`;
  }

  function buildStatusCellHtml(r, i, dis) {
    if (!state.statusEditable[i]) {
      return `<span>${esc(getStatusLabel(r))}</span>`;
    }
    const stVal = r.newProcessStatusId === undefined || r.newProcessStatusId === null ? "" : String(r.newProcessStatusId).trim();
    const isUnknown = stVal === "" || stVal === "?";
    const opts = [];
    if (isUnknown) {
      opts.push(`<option value="" selected>Chọn trạng thái</option>`);
    }
    STATUS_OPTIONS.forEach((o) => {
      opts.push(`<option value="${esc(o.value)}" ${!isUnknown && stVal === o.value ? "selected" : ""}>${esc(o.label)}</option>`);
    });
    return (
      `<select class="select input-sm cell-select-st ra-field" data-idx="${i}" data-key="newProcessStatusId" style="${isUnknown ? "border-color:var(--warn-fg)" : ""}" ${dis}>${opts.join("")}</select>` +
      `<div style="font-size:11px;margin-top:3px;color:var(--warn-fg)">Chọn đúng trạng thái đang có của đơn trên ILVG</div>`
    );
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
        <th>Loại đơn</th>
        <th>Thao tác</th>
        <th>Trạng thái mới</th>
        <th>Ngày mới</th>
        <th>Giờ mới</th>
      </tr>`;
      const rowsHtml = [];
      groups.forEach((g) => {
        if (grouped) rowsHtml.push(buildGroupHeader(g.key, g.tkId, 6));
        g.items.forEach(({ r, i }) => {
          const typeVal = r.requestTypeId === undefined || r.requestTypeId === null ? "" : String(r.requestTypeId).trim();
          const actKind = classifyAction(r);
          const isUnknownAct = actKind === "unknown";
          const isBlocked = isUnknownAct || [1, 8, 9, 14, 15, 16, 20, 21, 22, 23, 24, 25].includes(Number(typeVal));
          const actCellHtml = actKind === "cancel"
            ? `<span class="badge badge-warn">Hủy</span>`
            : (actKind === "update"
                ? `<span class="badge badge-info">Cập nhật</span>`
                : `<span class="badge badge-err">Chưa rõ thao tác</span><div style="font-size:11px;margin-top:2px;color:var(--err-fg)">Chỉ hỗ trợ Hủy hoặc Cập nhật</div>`);
          const dis = state.submitted || state.sending ? "disabled" : "";
          const sdDisp = compactToDisplayDate(r.startDate);
          const edDisp = compactToDisplayDate(r.endDate);
          const stDisp = compactToDisplayTime(r.startTime);
          const etDisp = compactToDisplayTime(r.endTime);
          rowsHtml.push(`<tr class="${isBlocked ? "row-blocked" : ""}">
            <td>
              <div class="mono"><strong>${esc(r.requestId)}</strong></div>
              ${r.employeeName ? `<div style="font-size:11.5px;margin-top:2px">${esc(r.employeeName)}</div>` : ""}
              ${r.currentStatus ? `<div class="muted" style="font-size:11px">Hiện tại: ${esc(r.currentStatus)}</div>` : ""}
            </td>
            <td>${buildTypeSelectHtml(r, i, dis)}</td>
            <td>${actCellHtml}</td>
            <td>${buildStatusCellHtml(r, i, dis)}</td>
            <td>
              <div style="display:flex;gap:4px">
                <input type="text" class="input input-sm cell-input-date ra-field" data-idx="${i}" data-key="startDate" value="${esc(sdDisp)}" placeholder="dd/MM/yyyy" ${dis} />
                <input type="text" class="input input-sm cell-input-date ra-field" data-idx="${i}" data-key="endDate" value="${esc(edDisp)}" placeholder="dd/MM/yyyy" ${dis} />
              </div>
            </td>
            <td>
              <div style="display:flex;gap:4px">
                <input type="text" class="input input-sm cell-input-time ra-field" data-idx="${i}" data-key="startTime" value="${esc(stDisp)}" placeholder="HH:mm" ${dis} />
                <input type="text" class="input input-sm cell-input-time ra-field" data-idx="${i}" data-key="endTime" value="${esc(etDisp)}" placeholder="HH:mm" ${dis} />
              </div>
            </td>
          </tr>`);
        });
      });
      tbody.innerHTML = rowsHtml.length ? rowsHtml.join("") : `<tr><td colspan="6" class="empty">Chưa có đơn nào.</td></tr>`;

      tbody.querySelectorAll(".ra-field").forEach((el) => {
        el.addEventListener("change", (ev) => {
          syncFieldEl(ev.target);
          runValidation();
        });
      });
    }

    tbody.querySelectorAll(".ra-tk-open").forEach((el) => {
      el.addEventListener("click", () => openLink(el.getAttribute("data-url")));
    });
    renderValidation();
  }

  function syncFieldEl(el) {
    const idx = Number(el.getAttribute("data-idx"));
    const key = el.getAttribute("data-key");
    if (!state.requests[idx] || !key) return;
    const raw = String(el.value || "").trim();
    if (key === "startDate" || key === "endDate") {
      state.requests[idx][key] = displayToCompactDate(raw);
    } else if (key === "startTime" || key === "endTime") {
      state.requests[idx][key] = displayToCompactTime(raw);
    } else if (key === "requestTypeId") {
      state.requests[idx].requestTypeId = raw;
      state.requests[idx].requestTypeName = raw ? (REQUEST_TYPE_OPTION_MAP[raw] || state.requestTypeLabels[raw] || "") : "";
    } else if (key === "newProcessStatusId") {
      state.requests[idx].newProcessStatusId = raw;
      state.requests[idx].newStatusLabel = raw ? (STATUS_OPTION_MAP[raw] || "") : "";
    } else {
      state.requests[idx][key] = raw;
    }
  }

  function syncAllInputsFromDom() {
    document.querySelectorAll("#ra-tbody .ra-field").forEach(syncFieldEl);
  }

  async function runValidation() {
    try {
      syncAllInputsFromDom();
      const res = await callTool("ilvg_validate_request_action", {
        mode: state.mode,
        requests: state.requests,
      });
      if (res && typeof res === "object") {
        state.validation = res;
        if (Array.isArray(res.rows) && state.mode !== "mo_khoa_cong") {
          res.rows.forEach((nr, i) => {
            const cur = state.requests[i];
            if (!cur) return;
            if (nr.requestTypeName && String(cur.requestTypeId ?? "").trim() === String(nr.requestTypeId ?? "").trim()) {
              cur.requestTypeName = nr.requestTypeName;
            }
            // Do NOT auto-fill a guessed status label when current row has blank/"?" or unknown code
            if (nr.newStatusLabel && String(cur.newProcessStatusId ?? "").trim() === String(nr.newProcessStatusId ?? "").trim()) {
              cur.newStatusLabel = nr.newStatusLabel;
            }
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
      state.requests = data.requests.map((r) => {
        const copy = Object.assign({}, r);
        if (state.mode !== "mo_khoa_cong" && isCancelAction(copy)) {
          copy.newProcessStatusId = "4";
          copy.newStatusLabel = "Đã hủy";
        }
        return copy;
      });
      state.statusEditable = state.requests.map((r) => {
        if (state.mode === "mo_khoa_cong" || classifyAction(r) !== "update") return false;
        const initSt = r.newProcessStatusId === undefined || r.newProcessStatusId === null ? "" : String(r.newProcessStatusId).trim();
        return initSt === "" || initSt === "?";
      });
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
    if (!state.validation || !state.validation.valid || hasAnyUnknownAction() || hasAnyUnselectedType() || hasAnyUnselectedStatus() || state.systemError) return;
    state.sending = true;
    renderTable();

    const isUnlock = state.mode === "mo_khoa_cong";
    const summaryRows = state.requests.map((r) => {
      const tk = rowTicketCode(r);
      const tkPart = tk ? `ticket #${tk}, ` : "";
      if (isUnlock) return `mở khóa công đơn ${r.requestId}` + (tk ? ` (ticket #${tk})` : "");
      const sd = compactToDisplayDate(r.startDate);
      const ed = compactToDisplayDate(r.endDate);
      const st = compactToDisplayTime(r.startTime);
      const et = compactToDisplayTime(r.endTime);
      const dates = (sd || ed) ? `, ngày ${sd || "-"} → ${ed || "-"}` : "";
      const times = (st || et) ? `, giờ ${st || "-"} → ${et || "-"}` : "";
      return `${r.action} đơn ${r.requestId} (${tkPart}loại ${getRequestTypeLabel(r)}, trạng thái ${getStatusLabel(r)}${dates}${times})`;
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
