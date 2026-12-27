"""ui://ilvg/review-builder.html — QTNS Check Phase, Review Form Builder & Pool Switcher."""

from .shared import build_mcp_app_html

_CSS = """
.tabs { display: flex; gap: 6px; flex-wrap: wrap; border-bottom: 1px solid var(--border); padding-bottom: 8px; }
.group-card {
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  padding: 10px;
  background: var(--bg-subtle);
  margin-top: 8px;
}
.group-head { display: flex; gap: 8px; align-items: center; justify-content: space-between; flex-wrap: wrap; margin-bottom: 8px; }
.sub-list { display: flex; flex-direction: column; gap: 5px; margin-top: 6px; }
.sub-row { display: grid; grid-template-columns: 1fr 1fr 84px auto; gap: 6px; align-items: center; }
.org-chips { display: flex; gap: 6px; flex-wrap: wrap; margin-top: 4px; }
.org-chip {
  display: inline-flex; align-items: center; gap: 5px;
  padding: 3px 8px; border-radius: 6px;
  border: 1px solid var(--border); background: var(--bg-elevated);
  font-size: 12px; cursor: pointer;
}
.org-chip.active { background: var(--accent-soft); border-color: var(--accent); color: var(--accent); }
.weight-bar { display: flex; align-items: center; gap: 8px; margin-top: 6px; font-size: 12px; font-weight: 600; }
.diff-changed { background: var(--accent-soft) !important; }
.rb-form-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px 12px;
}
.rb-form-grid .field,
.grid-3 .field { min-width: 0; }
.rb-form-grid .input,
.rb-form-grid .select,
.grid-3 .input,
.sub-row .input { width: 100%; min-width: 0; }
.rb-date-pair {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto minmax(0, 1fr);
  gap: 6px;
  align-items: center;
}
.rb-date-sep { color: var(--text-muted); font-size: 12px; user-select: none; }
@media (max-width: 600px) {
  .rb-form-grid { grid-template-columns: 1fr; }
}
"""

_BODY = """
<div class="header">
  <div>
    <h1 class="header-title">Quản lý Kỳ, Biểu mẫu &amp; Pool Đánh giá (QTNS UAT)</h1>
    <p class="header-sub">Không cần viết JSON — hệ thống tự kiểm tra ngày, tỷ trọng 100% và dựng cấu hình khi bạn xác nhận.</p>
  </div>
  <div class="header-actions">
    <span id="rb-ticket-link"></span>
    <button type="button" class="btn btn-sm" id="btn-display-mode" onclick="ILVGMcpApp.toggleDisplayMode()">Toàn màn hình</button>
  </div>
</div>

<div class="tabs" id="rb-tabs">
  <button type="button" class="pill" data-mode="create_phase">Tạo kỳ đánh giá</button>
  <button type="button" class="pill active" data-mode="create_form">Tạo biểu mẫu</button>
  <button type="button" class="pill" data-mode="edit_phase">Sửa / Bật tắt kỳ</button>
  <button type="button" class="pill" data-mode="edit_form">Sửa / Bật tắt biểu mẫu</button>
  <button type="button" class="pill" data-mode="switch_pool">Đổi người đánh giá pool</button>
</div>

<div id="rb-alerts"></div>
<div id="rb-form-area"></div>
<div id="rb-preview-area"></div>

<div class="footer-bar">
  <span class="footer-meta" id="rb-status">Chưa kiểm tra cấu hình</span>
  <div class="btn-row">
    <button type="button" class="btn btn-sm" id="rb-check">Kiểm tra &amp; Xem trước</button>
    <button type="button" class="btn btn-primary" id="rb-confirm" disabled>Xác nhận thực hiện</button>
  </div>
</div>
"""

_JS = r"""
(function () {
  const { esc, normTicketCode, sdpTicketUrl, openLink, callTool, sendMessage, updateModelContext, showToast, setErrors, setupQuickMailScreen } = window.ILVGMcpApp;
  const quickMail = setupQuickMailScreen();
  const ROLE_LABELS = {
    nguoi_danh_gia: "Người đánh giá (QLTT)",
    nguoi_phe_duyet: "Người phê duyệt (CBLĐ)",
    nguoi_uy_quyen: "Người được ủy quyền",
  };
  const DEFAULT_FORM_TYPE_OPTIONS = [
    { code: "OFF", label: "Tắt / không đánh giá" },
    { code: "NV", label: "Nhân viên" },
    { code: "LD", label: "Lãnh đạo" },
    { code: "360NF", label: "Đánh giá 360" },
  ];
  const DEFAULT_REVIEW_STREAMS = [
    { code: "0NF", name: "0 Level" },
    { code: "1NF", name: "1 Level" },
    { code: "2NF", name: "2 Level" },
    { code: "360NF", name: "Đánh giá 360" },
    { code: "360NF_WEIGHT", name: "360 - Tỷ trọng" },
  ];
  const SUPPORTED_FORM_TYPES = new Set(["OFF", "NV", "LD", "360NF"]);
  const SUPPORTED_STREAM_CODES = new Set(["0NF", "1NF", "2NF", "360NF", "360NF_WEIGHT"]);

  let state = {
    mode: "create_form",
    ticketCode: "",
    ticketId: "",
    sdpBaseUrl: "",
    systemError: "",
    mailTargets: [],
    checkPhases: [],
    orgUnits: [],
    reviewStreams: [],
    formTypeOptions: [],
    rawReviewStreams: [],
    rawFormTypeOptions: [],
    warnings: [],
    current: {},
    form: {
      id: "",
      name: "",
      description: "",
      checkPhaseId: "",
      formType: "",
      reviewStreamCode: "",
      year: String(new Date().getFullYear()),
      startDate: "",
      endDate: "",
      quarterStartDate: "",
      quarterEndDate: "",
      isQuarterly: false,
      status: "",
      orgIds: [],
      simpleConfigs: [{ weight: "N/A", vi: "Không áp dụng", en: "Not applicable" }],
      groups: [],
      poolId: "",
      poolName: "",
      employeeId: "",
      employeeName: "",
      role: "nguoi_danh_gia",
      newPersonId: "",
      newPersonName: "",
    },
    lastValidation: null,
    submitted: false,
    sending: false,
  };

  function invalidatePreview() {
    state.lastValidation = null;
    if (!state.submitted && !state.sending) {
      document.getElementById("rb-confirm").disabled = true;
      document.getElementById("rb-preview-area").innerHTML = "";
      document.getElementById("rb-status").textContent = "Đã chỉnh sửa — bấm Kiểm tra & Xem trước";
    }
  }

  function sumWeights(arr, key) {
    return (arr || []).reduce((acc, it) => {
      const n = Number(String(it[key] ?? "").replace(",", "."));
      return acc + (Number.isFinite(n) ? n : 0);
    }, 0);
  }

  function isoToDisplayDate(raw) {
    const s = String(raw || "").trim();
    const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(s);
    if (m) return `${m[3]}/${m[2]}/${m[1]}`;
    return s;
  }

  function displayToIsoDate(raw) {
    const s = String(raw || "").trim();
    if (!s) return "";
    const m = /^(\d{2})\/(\d{2})\/(\d{4})$/.exec(s);
    if (m) return `${m[3]}-${m[2]}-${m[1]}`;
    return s;
  }

  function formatNamed(name, id) {
    const n = String(name || "").trim();
    const code = String(id || "").trim();
    if (n) return n;
    if (code) return `Chưa có tên (ID ${code})`;
    return "";
  }

  function formatOrgName(id) {
    const sid = String(id || "").trim();
    if (!sid) return "";
    const match = state.orgUnits.find((o) => String(o.organization_id) === sid);
    if (match && String(match.organization_name || "").trim()) {
      return String(match.organization_name).trim();
    }
    return `Chưa có tên (ID ${sid})`;
  }

  function formatOrgList(idsOrStr) {
    const list = Array.isArray(idsOrStr)
      ? idsOrStr.map((x) => String(x || "").trim()).filter(Boolean)
      : String(idsOrStr || "").split(",").map((x) => x.trim()).filter(Boolean);
    return list.map(formatOrgName).join(", ");
  }

  function sanitizeCodeLabelList(raw, nameKey) {
    const out = [];
    if (!Array.isArray(raw)) return out;
    const seen = new Set();
    raw.forEach((item) => {
      if (!item || typeof item !== "object") return;
      const code = String(item.code || "").trim();
      const text = String(item[nameKey] || "").trim();
      if (!code || !text || seen.has(code)) return;
      seen.add(code);
      const entry = { code };
      entry[nameKey] = text;
      out.push(entry);
    });
    return out;
  }

  function activeFormTypeOptions() {
    return state.formTypeOptions.length ? state.formTypeOptions : DEFAULT_FORM_TYPE_OPTIONS;
  }

  function activeReviewStreams() {
    return state.reviewStreams.length ? state.reviewStreams : DEFAULT_REVIEW_STREAMS;
  }

  function getFormTypeLabel(code) {
    const c = String(code || "").trim();
    if (!c) return "";
    const found = activeFormTypeOptions().find((o) => String(o.code) === c);
    if (found) return found.label;
    return `Chưa có tên (ID ${c})`;
  }

  function getStreamLabel(code) {
    const c = String(code || "").trim();
    if (!c) return "";
    const found = activeReviewStreams().find((s) => String(s.code) === c);
    if (found) return found.name;
    return `Chưa có tên (ID ${c})`;
  }

  function getSelectionErrors() {
    const errs = [];
    const f = state.form;
    if (state.mode === "create_form") {
      if (state.checkPhases.length && f.checkPhaseId) {
        const okPhase = state.checkPhases.some((p) => String(p.id) === String(f.checkPhaseId));
        if (!okPhase) errs.push(`Kỳ đánh giá (${formatNamed("", f.checkPhaseId)}): Không có trong danh sách.`);
      }
      const ftList = activeFormTypeOptions();
      if (f.formType) {
        const inFt = ftList.some((o) => String(o.code) === String(f.formType));
        if (!inFt) errs.push(`Loại biểu mẫu (${getFormTypeLabel(f.formType)}): Không có trong danh sách.`);
        else if (!SUPPORTED_FORM_TYPES.has(String(f.formType))) errs.push(`Loại biểu mẫu ${getFormTypeLabel(f.formType)}: Chưa hỗ trợ tạo trên thẻ.`);
      }
      const stList = activeReviewStreams();
      if (f.reviewStreamCode) {
        const inSt = stList.some((s) => String(s.code) === String(f.reviewStreamCode));
        if (!inSt) errs.push(`Luồng đánh giá (${getStreamLabel(f.reviewStreamCode)}): Không có trong danh sách.`);
        else if (!SUPPORTED_STREAM_CODES.has(String(f.reviewStreamCode))) errs.push(`Luồng đánh giá ${getStreamLabel(f.reviewStreamCode)}: Chưa hỗ trợ tạo trên thẻ.`);
      }
    }
    if ((state.mode === "create_phase" || state.mode === "edit_phase" || state.mode === "create_form") && state.orgUnits.length) {
      const validIds = new Set(state.orgUnits.map((o) => String(o.organization_id)));
      const missing = (f.orgIds || []).map(String).filter((id) => id && !validIds.has(id));
      missing.forEach((id) => errs.push(`Đơn vị (${formatOrgName(id)}): Không có trong danh sách.`));
    }
    return errs;
  }

  function isUnsupportedCreateFormSelection() {
    if (state.mode !== "create_form") return false;
    const f = state.form;
    const ftUnknown = Boolean(f.formType) && !SUPPORTED_FORM_TYPES.has(String(f.formType));
    const stUnknown = Boolean(f.reviewStreamCode) && !SUPPORTED_STREAM_CODES.has(String(f.reviewStreamCode));
    return ftUnknown || stUnknown;
  }

  function getPhaseLabel(phaseId) {
    const pid = String(phaseId || "").trim();
    if (!pid) return "";
    const found = state.checkPhases.find((p) => String(p.id) === pid);
    if (found) return formatNamed(found.name, found.id);
    return `Chưa có tên (ID ${pid})`;
  }

  function curVal(key) {
    const v = state.current && state.current[key];
    return v !== undefined && v !== null && String(v).trim() !== "" ? String(v).trim() : "";
  }

  function fmtCur(val) {
    return val ? esc(val) : `<span class="muted">chưa có</span>`;
  }

  function statusLabel(st) {
    if (st === "bat") return "Bật";
    if (st === "tat") return "Tắt";
    return st || "";
  }

  function renderTabs() {
    document.querySelectorAll("#rb-tabs .pill").forEach((b) => {
      b.classList.toggle("active", b.getAttribute("data-mode") === state.mode);
    });
  }

  function renderAlerts() {
    const parts = [];
    const iconErrs = [];
    if (state.systemError) iconErrs.push(state.systemError);
    if (Array.isArray(state.warnings) && state.warnings.length) {
      parts.push(`<div class="banner banner-warn">${state.warnings.map((w) => `<div>• ${esc(w)}</div>`).join("")}</div>`);
    }
    const selErrs = getSelectionErrors();
    const valErrs = (state.lastValidation && state.lastValidation.errors) || [];
    const mergedErrs = [];
    selErrs.forEach((e) => { if (!mergedErrs.includes(e)) mergedErrs.push(e); });
    valErrs.forEach((e) => { if (!mergedErrs.includes(e)) mergedErrs.push(e); });
    if (mergedErrs.length) {
      mergedErrs.forEach((e) => iconErrs.push(e));
      parts.push(`<div class="banner banner-err"><strong>Chưa hợp lệ:</strong>${mergedErrs.map((e) => `<div>• ${esc(e)}</div>`).join("")}</div>`);
    }
    if (state.lastValidation && state.lastValidation.warnings && state.lastValidation.warnings.length) {
      parts.push(`<div class="banner banner-warn"><strong>Lưu ý:</strong>${state.lastValidation.warnings.map((w) => `<div>• ${esc(w)}</div>`).join("")}</div>`);
    }
    setErrors(iconErrs);
    document.getElementById("rb-alerts").innerHTML = parts.join("");
    if (selErrs.length && !state.submitted && !state.sending) {
      document.getElementById("rb-confirm").disabled = true;
    }
  }

  function renderOrgSelector(dis) {
    if (!state.orgUnits.length) {
      const names = formatOrgList(state.form.orgIds);
      return `<div class="muted" style="font-size:12px">${names ? esc(names) : "Chưa có danh sách đơn vị để chọn."}</div>`;
    }
    const validIds = new Set(state.orgUnits.map((o) => String(o.organization_id)));
    const sel = new Set((state.form.orgIds || []).map(String));
    const chips = state.orgUnits.map((o) => {
      const id = String(o.organization_id);
      const label = formatNamed(o.organization_name, id);
      const act = sel.has(id);
      return `<button type="button" class="org-chip ${act ? "active" : ""}" data-org="${esc(id)}" ${dis || ""}>${act ? "✓ " : ""}${esc(label)}</button>`;
    });
    const missing = Array.from(sel).filter((id) => id && !validIds.has(id));
    missing.forEach((id) => {
      chips.push(`<button type="button" class="org-chip" data-org="${esc(id)}" style="border-color:var(--err-fg);color:var(--err-fg)" ${dis || ""}>× ${esc(formatOrgName(id))} — Không có trong danh sách</button>`);
    });
    const errNote = missing.length
      ? `<div style="font-size:11px;color:var(--err-fg);margin-top:3px">Có đơn vị Không có trong danh sách. Bấm vào để bỏ.</div>`
      : "";
    return `<div class="org-chips">${chips.join("")}</div>${errNote}`;
  }

  function renderDiffRow(label, currentStr, newCompareStr, inputHtml, extraNote) {
    const changed = Boolean(String(newCompareStr || "").trim()) && String(newCompareStr).trim() !== String(currentStr || "").trim();
    return `<tr class="${changed ? "diff-changed" : ""}">
      <td><strong>${esc(label)}</strong>${changed ? ` <span class="badge badge-info">Đang đổi</span>` : ""}</td>
      <td>${fmtCur(currentStr)}</td>
      <td>${inputHtml}${extraNote ? `<div class="muted" style="font-size:11px;margin-top:2px">${extraNote}</div>` : ""}</td>
    </tr>`;
  }

  function renderForm() {
    const tkSpan = document.getElementById("rb-ticket-link");
    if (state.ticketCode) {
      const url = sdpTicketUrl(state.ticketId, state.sdpBaseUrl);
      tkSpan.innerHTML = url
        ? `<button type="button" class="btn btn-sm btn-ghost" id="rb-open-tk">#${esc(state.ticketCode)} ↗</button>`
        : `<span class="badge badge-neutral">#${esc(state.ticketCode)}</span>`;
      const ob = document.getElementById("rb-open-tk");
      if (ob) ob.addEventListener("click", () => openLink(url));
    } else tkSpan.innerHTML = "";

    const f = state.form;
    const area = document.getElementById("rb-form-area");
    const dis = state.submitted || state.sending ? "disabled" : "";

    if (state.mode === "switch_pool") {
      const curHolder = formatNamed(curVal("personName"), curVal("personId"));
      const newHolder = formatNamed(f.newPersonName, f.newPersonId);
      const isRevokeDelegate = f.role === "nguoi_uy_quyen" && !String(f.newPersonId || "").trim();
      const poolText = formatNamed(f.poolName, f.poolId);
      const empText = formatNamed(f.employeeName, f.employeeId);
      const newChanged = (isRevokeDelegate && curHolder) || (f.newPersonId && f.newPersonId !== curVal("personId"));
      area.innerHTML = `<div class="card">
        <div class="grid-3" style="margin-bottom:10px">
          <div class="field"><label>Pool đánh giá</label>
            <div class="qm-to">${esc(poolText || "Chưa chọn pool")}</div>
          </div>
          <div class="field"><label>Nhân viên được đánh giá</label>
            <div class="qm-to">${esc(empText || "Chưa chọn nhân viên")}</div>
          </div>
          <div class="field"><label>Vai trò cần đổi</label>
            <select class="select rb-inp" data-key="role" ${dis}>
              <option value="nguoi_danh_gia" ${f.role === "nguoi_danh_gia" ? "selected" : ""}>Người đánh giá (QLTT)</option>
              <option value="nguoi_phe_duyet" ${f.role === "nguoi_phe_duyet" ? "selected" : ""}>Người phê duyệt (CBLĐ)</option>
              <option value="nguoi_uy_quyen" ${f.role === "nguoi_uy_quyen" ? "selected" : ""}>Người được ủy quyền</option>
            </select>
          </div>
        </div>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Mục</th><th>Hiện tại</th><th>Mới</th></tr></thead>
            <tbody>
              <tr class="${newChanged ? "diff-changed" : ""}">
                <td><strong>${esc(ROLE_LABELS[f.role] || f.role)}</strong></td>
                <td>${fmtCur(curHolder)}</td>
                <td>
                  ${isRevokeDelegate
                    ? `<span class="badge badge-warn">Bỏ ủy quyền</span>`
                    : (newHolder
                        ? `<div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap"><strong>${esc(newHolder)}</strong>${f.role === "nguoi_uy_quyen" ? `<button type="button" class="btn btn-sm" id="rb-revoke-del" ${dis}>Bỏ ủy quyền</button>` : ""}</div>`
                        : `<span class="muted">Chưa có người mới</span>`)}
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>`;
      bindCommonInputs();
      const revBtn = document.getElementById("rb-revoke-del");
      if (revBtn) revBtn.addEventListener("click", () => {
        state.form.newPersonId = "";
        state.form.newPersonName = "";
        invalidatePreview();
        renderForm();
      });
      return;
    }

    if (state.mode === "edit_phase" || state.mode === "edit_form") {
      const noun = state.mode === "edit_phase" ? "Kỳ đánh giá" : "Biểu mẫu";
      const entityLabel = formatNamed(curVal("name") || f.name, f.id);
      const curSt = statusLabel(curVal("status"));
      const curStartDisp = isoToDisplayDate(curVal("startDate"));
      const newStartDisp = isoToDisplayDate(f.startDate);
      const curEndDisp = isoToDisplayDate(curVal("endDate"));
      const newEndDisp = isoToDisplayDate(f.endDate);
      const curOrgsDisp = formatOrgList(curVal("orgIds"));
      const newOrgsDisp = formatOrgList(f.orgIds);
      const rows = [
        renderDiffRow("Tên", curVal("name"), f.name, `<input class="input input-sm rb-inp" data-key="name" value="${esc(f.name)}" placeholder="Để trống = giữ nguyên" style="width:100%" ${dis} />`),
        renderDiffRow("Mô tả", curVal("description"), f.description, `<input class="input input-sm rb-inp" data-key="description" value="${esc(f.description)}" placeholder="Để trống = giữ nguyên" style="width:100%" ${dis} />`),
        renderDiffRow("Ngày bắt đầu", curStartDisp, newStartDisp, `<input type="text" class="input input-sm rb-date" data-key="startDate" value="${esc(newStartDisp)}" placeholder="dd/MM/yyyy" ${dis} />`),
        renderDiffRow("Ngày kết thúc (gia hạn)", curEndDisp, newEndDisp, `<input type="text" class="input input-sm rb-date" data-key="endDate" value="${esc(newEndDisp)}" placeholder="dd/MM/yyyy" ${dis} />`),
        renderDiffRow(
          "Trạng thái",
          curSt,
          statusLabel(f.status),
          `<select class="select input-sm rb-inp" data-key="status" ${dis}>
            <option value="" ${!f.status ? "selected" : ""}>Giữ nguyên</option>
            <option value="bat" ${f.status === "bat" ? "selected" : ""}>Bật (kích hoạt)</option>
            <option value="tat" ${f.status === "tat" ? "selected" : ""}>Tắt (vô hiệu hóa)</option>
          </select>`,
          "QTNS không có chức năng xóa: yêu cầu xóa sẽ chuyển sang Tắt."
        ),
      ];
      if (state.mode === "edit_phase") {
        const curQsDisp = isoToDisplayDate(curVal("quarterStartDate"));
        const newQsDisp = isoToDisplayDate(f.quarterStartDate);
        const curQeDisp = isoToDisplayDate(curVal("quarterEndDate"));
        const newQeDisp = isoToDisplayDate(f.quarterEndDate);
        rows.push(
          renderDiffRow("Đơn vị cấp 2", curOrgsDisp, newOrgsDisp, renderOrgSelector(dis)),
          renderDiffRow("Bắt đầu quý", curQsDisp, newQsDisp, `<input type="text" class="input input-sm rb-date" data-key="quarterStartDate" value="${esc(newQsDisp)}" placeholder="dd/MM/yyyy" ${dis} />`),
          renderDiffRow("Kết thúc quý", curQeDisp, newQeDisp, `<input type="text" class="input input-sm rb-date" data-key="quarterEndDate" value="${esc(newQeDisp)}" placeholder="dd/MM/yyyy" ${dis} />`)
        );
      }
      area.innerHTML = `<div class="card">
        <div class="field" style="margin-bottom:10px">
          <label>${esc(noun)}</label>
          <div class="qm-to"><strong>${esc(entityLabel || "Chưa chọn")}</strong></div>
        </div>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Mục</th><th>Hiện tại</th><th>Mới (để trống = giữ nguyên)</th></tr></thead>
            <tbody>${rows.join("")}</tbody>
          </table>
        </div>
      </div>`;
      bindCommonInputs();
      return;
    }

    if (state.mode === "create_phase") {
      area.innerHTML = `<div class="card">
        <div class="rb-form-grid">
          <div class="field"><label>Tên kỳ đánh giá</label><input class="input rb-inp" data-key="name" value="${esc(f.name)}" placeholder="vd: Kỳ đánh giá Q1/2027" ${dis} /></div>
          <div class="field"><label>Đánh giá theo quý?</label>
            <select class="select" id="f-quarterly" ${dis}>
              <option value="false" ${!f.isQuarterly ? "selected" : ""}>Không</option>
              <option value="true" ${f.isQuarterly ? "selected" : ""}>Có</option>
            </select>
          </div>
          <div class="field"><label>Ngày bắt đầu</label><input type="text" class="input rb-date" data-key="startDate" value="${esc(isoToDisplayDate(f.startDate))}" placeholder="dd/MM/yyyy" ${dis} /></div>
          <div class="field"><label>Ngày kết thúc</label><input type="text" class="input rb-date" data-key="endDate" value="${esc(isoToDisplayDate(f.endDate))}" placeholder="dd/MM/yyyy" ${dis} /></div>
        </div>
        <div class="field" style="margin-top:10px"><label>Đơn vị cấp 2 áp dụng</label>${renderOrgSelector(dis)}</div>
        <div class="field" style="margin-top:10px"><label>Mô tả (tùy chọn)</label><textarea class="textarea rb-inp" data-key="description" ${dis}>${esc(f.description)}</textarea></div>
      </div>`;
      bindCommonInputs();
      return;
    }

    // create_form
    const ftList = activeFormTypeOptions();
    const stList = activeReviewStreams();
    const phaseMissing = Boolean(f.checkPhaseId) && state.checkPhases.length > 0 && !state.checkPhases.some((p) => String(p.id) === String(f.checkPhaseId));
    const ftMissing = Boolean(f.formType) && !ftList.some((o) => String(o.code) === String(f.formType));
    const stMissing = Boolean(f.reviewStreamCode) && !stList.some((s) => String(s.code) === String(f.reviewStreamCode));
    const ftUnsupported = Boolean(f.formType) && !ftMissing && !SUPPORTED_FORM_TYPES.has(String(f.formType));
    const stUnsupported = Boolean(f.reviewStreamCode) && !stMissing && !SUPPORTED_STREAM_CODES.has(String(f.reviewStreamCode));

    const phaseOpts = state.checkPhases.map((p) => {
      const pName = formatNamed(p.name, p.id);
      const sd = isoToDisplayDate(p.startDate);
      const ed = isoToDisplayDate(p.endDate);
      const range = (sd || ed) ? ` (${sd || "-"} → ${ed || "-"})` : "";
      return `<option value="${esc(p.id)}" ${String(f.checkPhaseId) === String(p.id) ? "selected" : ""}>${esc(pName + range)}</option>`;
    }).join("") + (phaseMissing
      ? `<option value="${esc(f.checkPhaseId)}" selected>${esc(getPhaseLabel(f.checkPhaseId))} — Không có trong danh sách</option>`
      : "");
    const streamOpts = stList.map((s) =>
      `<option value="${esc(s.code)}" ${String(f.reviewStreamCode) === String(s.code) ? "selected" : ""}>${esc(formatNamed(s.name, s.code))}</option>`
    ).join("");
    const ftOpts = ftList.map((o) =>
      `<option value="${esc(o.code)}" ${String(f.formType) === String(o.code) ? "selected" : ""}>${esc(o.label)}</option>`
    ).join("");
    const extraFtOpt = ftMissing
      ? `<option value="${esc(f.formType)}" selected>${esc(getFormTypeLabel(f.formType))} — Không có trong danh sách</option>`
      : "";
    const extraStreamOpt = stMissing
      ? `<option value="${esc(f.reviewStreamCode)}" selected>${esc(getStreamLabel(f.reviewStreamCode))} — Không có trong danh sách</option>`
      : "";

    let configHtml = "";
    if (ftUnsupported || stUnsupported) {
      const badNames = [];
      if (ftUnsupported) badNames.push(getFormTypeLabel(f.formType));
      if (stUnsupported) badNames.push(getStreamLabel(f.reviewStreamCode));
      configHtml = `<div class="banner banner-err" style="margin-top:8px"><strong>Chưa hỗ trợ tạo trên thẻ:</strong> ${esc(badNames.join(", "))}. Không tự sinh cấu hình.</div>`;
    } else if (ftMissing || stMissing) {
      configHtml = `<div class="banner banner-err" style="margin-top:8px"><strong>Không có trong danh sách:</strong> vui lòng chọn lại loại biểu mẫu / luồng đánh giá hợp lệ.</div>`;
    } else if (!f.formType || !f.reviewStreamCode) {
      configHtml = `<div class="banner banner-info" style="margin-top:8px">Chọn loại biểu mẫu và luồng đánh giá để tiếp tục cấu hình.</div>`;
    } else if (f.formType === "OFF") {
      configHtml = `<div class="banner banner-info" style="margin-top:8px">Loại Tắt / không đánh giá không cần cấu hình đầu mục hay thang điểm.</div>`;
    } else if (f.formType === "360NF" && f.reviewStreamCode === "360NF") {
      configHtml = `<div class="group-card">
        <div class="group-head"><strong>Thang điểm đánh giá 360</strong><button type="button" class="btn btn-sm" id="rb-add-simple" ${dis}>+ Thêm mức điểm</button></div>
        <div class="sub-list">${(f.simpleConfigs || []).map((c, ci) =>
          `<div class="sub-row">
            <input class="input input-sm rb-simple" data-ci="${ci}" data-k="vi" value="${esc(c.vi)}" placeholder="Nội dung tiếng Việt" ${dis} />
            <input class="input input-sm rb-simple" data-ci="${ci}" data-k="en" value="${esc(c.en)}" placeholder="Nội dung tiếng Anh" ${dis} />
            <input class="input input-sm rb-simple" data-ci="${ci}" data-k="weight" value="${esc(c.weight)}" placeholder="Điểm" ${dis} />
            <button type="button" class="btn btn-sm btn-danger rb-del-simple" data-ci="${ci}" ${dis}>×</button>
          </div>`
        ).join("")}</div>
      </div>`;
    } else {
      const gTotal = sumWeights(f.groups, "groupWeight");
      const gOk = Math.abs(gTotal - 100) < 0.01;
      const is360W = f.formType === "360NF" && f.reviewStreamCode === "360NF_WEIGHT";
      configHtml = `<div style="margin-top:10px">
        <div class="group-head">
          <div class="weight-bar" style="margin-top:0">
            <span>Đầu mục lớn — Tổng tỷ trọng: <span style="color:${gOk ? "var(--ok-fg)" : "var(--err-fg)"}">${Number(gTotal.toFixed(4))}%</span> / 100%</span>
            <div class="meter ${gOk ? "" : "err"}" style="width:120px"><span style="width:${Math.min(100, Math.max(0, gTotal))}%"></span></div>
          </div>
          <button type="button" class="btn btn-sm" id="rb-add-group" ${dis}>+ Thêm đầu mục lớn</button>
        </div>
        ${(f.groups || []).map((g, gi) => {
          const tTotal = is360W ? sumWeights(g.targets, "weight") : null;
          const tOk = tTotal === null || (g.targets || []).length === 0 || Math.abs(tTotal - 100) < 0.01;
          return `<div class="group-card">
            <div class="group-head">
              <strong>Đầu mục #${gi + 1}</strong>
              <button type="button" class="btn btn-sm btn-danger rb-del-group" data-gi="${gi}" ${dis}>Xóa đầu mục</button>
            </div>
            <div class="grid-3">
              <div class="field"><label>Tên (Việt)</label><input class="input input-sm rb-g" data-gi="${gi}" data-k="nameVi" value="${esc(g.nameVi)}" ${dis} /></div>
              <div class="field"><label>Tên (Anh)</label><input class="input input-sm rb-g" data-gi="${gi}" data-k="nameEn" value="${esc(g.nameEn)}" ${dis} /></div>
              <div class="field"><label>Tỷ trọng (%)</label><input class="input input-sm rb-g" data-gi="${gi}" data-k="groupWeight" value="${esc(g.groupWeight)}" ${dis} /></div>
            </div>
            <div style="margin-top:8px">
              <div class="group-head" style="margin-bottom:4px">
                <span class="muted" style="font-size:11.5px;font-weight:600">Thang điểm (${(g.configs || []).length} mức)</span>
                <button type="button" class="btn btn-sm rb-add-cfg" data-gi="${gi}" ${dis}>+ Mức điểm</button>
              </div>
              <div class="sub-list">${(g.configs || []).map((c, ci) =>
                `<div class="sub-row">
                  <input class="input input-sm rb-cfg" data-gi="${gi}" data-ci="${ci}" data-k="vi" value="${esc(c.vi)}" placeholder="Mô tả Việt" ${dis} />
                  <input class="input input-sm rb-cfg" data-gi="${gi}" data-ci="${ci}" data-k="en" value="${esc(c.en)}" placeholder="Mô tả Anh" ${dis} />
                  <input class="input input-sm rb-cfg" data-gi="${gi}" data-ci="${ci}" data-k="weight" value="${esc(c.weight)}" placeholder="Điểm" ${dis} />
                  <button type="button" class="btn btn-sm btn-danger rb-del-cfg" data-gi="${gi}" data-ci="${ci}" ${dis}>×</button>
                </div>`
              ).join("")}</div>
            </div>
            ${is360W ? `<div style="margin-top:8px">
              <div class="group-head" style="margin-bottom:4px">
                <span class="muted" style="font-size:11.5px;font-weight:600">Tiêu chí — Tổng trọng số: <span style="color:${tOk ? "var(--ok-fg)" : "var(--err-fg)"}">${Number((tTotal || 0).toFixed(4))}%</span> / 100%</span>
                <button type="button" class="btn btn-sm rb-add-tgt" data-gi="${gi}" ${dis}>+ Tiêu chí</button>
              </div>
              <div class="sub-list">${(g.targets || []).map((t, ti) =>
                `<div class="sub-row">
                  <input class="input input-sm rb-tgt" data-gi="${gi}" data-ti="${ti}" data-k="nameVi" value="${esc(t.nameVi)}" placeholder="Tiêu chí Việt" ${dis} />
                  <input class="input input-sm rb-tgt" data-gi="${gi}" data-ti="${ti}" data-k="nameEn" value="${esc(t.nameEn)}" placeholder="Tiêu chí Anh" ${dis} />
                  <input class="input input-sm rb-tgt" data-gi="${gi}" data-ti="${ti}" data-k="weight" value="${esc(t.weight)}" placeholder="%" ${dis} />
                  <button type="button" class="btn btn-sm btn-danger rb-del-tgt" data-gi="${gi}" data-ti="${ti}" ${dis}>×</button>
                </div>`
              ).join("")}</div>
            </div>` : ""}
          </div>`;
        }).join("")}
      </div>`;
    }

    const phaseFieldHtml = state.checkPhases.length
      ? `<select class="select rb-inp" data-key="checkPhaseId" ${phaseMissing ? 'style="border-color:var(--err-fg)"' : ""} ${dis}><option value="" ${!f.checkPhaseId ? "selected" : ""}>-- Chọn kỳ --</option>${phaseOpts}</select>` +
        (phaseMissing ? `<div style="font-size:11px;color:var(--err-fg);margin-top:3px">Không có trong danh sách</div>` : "")
      : `<div class="qm-to">${esc(getPhaseLabel(f.checkPhaseId) || "Chưa có kỳ đánh giá")}</div>`;

    area.innerHTML = `<div class="card">
      <div class="rb-form-grid">
        <div class="field"><label>Tên biểu mẫu</label><input class="input rb-inp" data-key="name" value="${esc(f.name)}" placeholder="vd: Biểu mẫu 360 KPI Q1/2027" ${dis} /></div>
        <div class="field"><label>Kỳ đánh giá</label>${phaseFieldHtml}</div>
        <div class="field"><label>Loại biểu mẫu</label>
          <select class="select" id="f-formtype" ${(ftMissing || ftUnsupported) ? 'style="border-color:var(--err-fg)"' : ""} ${dis}><option value="" ${!f.formType ? "selected" : ""}>-- Chọn loại biểu mẫu --</option>${ftOpts}${extraFtOpt}</select>
          ${ftMissing ? `<div style="font-size:11px;color:var(--err-fg);margin-top:3px">Không có trong danh sách</div>` : (ftUnsupported ? `<div style="font-size:11px;color:var(--err-fg);margin-top:3px">Chưa hỗ trợ tạo trên thẻ</div>` : "")}
        </div>
        <div class="field"><label>Luồng đánh giá</label>
          <select class="select" id="f-stream" ${(stMissing || stUnsupported) ? 'style="border-color:var(--err-fg)"' : ""} ${dis}><option value="" ${!f.reviewStreamCode ? "selected" : ""}>-- Chọn luồng đánh giá --</option>${streamOpts}${extraStreamOpt}</select>
          ${stMissing ? `<div style="font-size:11px;color:var(--err-fg);margin-top:3px">Không có trong danh sách</div>` : (stUnsupported ? `<div style="font-size:11px;color:var(--err-fg);margin-top:3px">Chưa hỗ trợ tạo trên thẻ</div>` : "")}
        </div>
        <div class="field"><label>Năm</label><input type="text" class="input rb-inp" data-key="year" value="${esc(f.year)}" placeholder="vd: 2027" ${dis} /></div>
        <div class="field"><label>Thời gian (bắt đầu → kết thúc)</label>
          <div class="rb-date-pair">
            <input type="text" class="input rb-date" data-key="startDate" value="${esc(isoToDisplayDate(f.startDate))}" placeholder="dd/MM/yyyy" ${dis} />
            <span class="rb-date-sep" aria-hidden="true">→</span>
            <input type="text" class="input rb-date" data-key="endDate" value="${esc(isoToDisplayDate(f.endDate))}" placeholder="dd/MM/yyyy" ${dis} />
          </div>
        </div>
      </div>
      <div class="field" style="margin-top:10px"><label>Đơn vị áp dụng</label>${renderOrgSelector(dis)}</div>
      ${configHtml}
    </div>`;

    bindCommonInputs();
    const ft = document.getElementById("f-formtype");
    if (ft) ft.addEventListener("change", (ev) => { f.formType = ev.target.value; invalidatePreview(); renderAlerts(); renderForm(); });
    const fs = document.getElementById("f-stream");
    if (fs) fs.addEventListener("change", (ev) => { f.reviewStreamCode = ev.target.value; invalidatePreview(); renderAlerts(); renderForm(); });

    const addSimple = document.getElementById("rb-add-simple");
    if (addSimple) addSimple.addEventListener("click", () => {
      f.simpleConfigs.push({ weight: "", vi: "", en: "" }); invalidatePreview(); renderForm();
    });
    area.querySelectorAll(".rb-simple").forEach((el) => el.addEventListener("change", (ev) => {
      f.simpleConfigs[Number(ev.target.dataset.ci)][ev.target.dataset.k] = ev.target.value; invalidatePreview();
    }));
    area.querySelectorAll(".rb-del-simple").forEach((el) => el.addEventListener("click", (ev) => {
      f.simpleConfigs.splice(Number(ev.target.dataset.ci), 1); invalidatePreview(); renderForm();
    }));

    const addGroup = document.getElementById("rb-add-group");
    if (addGroup) addGroup.addEventListener("click", () => {
      f.groups.push({ nameVi: "", nameEn: "", groupWeight: "0", configs: [{ weight: "N/A", vi: "Không áp dụng", en: "Not applicable" }], targets: [] });
      invalidatePreview(); renderForm();
    });
    area.querySelectorAll(".rb-del-group").forEach((el) => el.addEventListener("click", (ev) => {
      f.groups.splice(Number(ev.target.dataset.gi), 1); invalidatePreview(); renderForm();
    }));
    area.querySelectorAll(".rb-g").forEach((el) => el.addEventListener("change", (ev) => {
      f.groups[Number(ev.target.dataset.gi)][ev.target.dataset.k] = ev.target.value; invalidatePreview();
      if (ev.target.dataset.k === "groupWeight") renderForm();
    }));
    area.querySelectorAll(".rb-add-cfg").forEach((el) => el.addEventListener("click", (ev) => {
      f.groups[Number(ev.target.dataset.gi)].configs.push({ weight: "", vi: "", en: "" }); invalidatePreview(); renderForm();
    }));
    area.querySelectorAll(".rb-del-cfg").forEach((el) => el.addEventListener("click", (ev) => {
      f.groups[Number(ev.target.dataset.gi)].configs.splice(Number(ev.target.dataset.ci), 1); invalidatePreview(); renderForm();
    }));
    area.querySelectorAll(".rb-cfg").forEach((el) => el.addEventListener("change", (ev) => {
      f.groups[Number(ev.target.dataset.gi)].configs[Number(ev.target.dataset.ci)][ev.target.dataset.k] = ev.target.value;
      invalidatePreview();
    }));
    area.querySelectorAll(".rb-add-tgt").forEach((el) => el.addEventListener("click", (ev) => {
      f.groups[Number(ev.target.dataset.gi)].targets.push({ nameVi: "", nameEn: "", weight: "0" }); invalidatePreview(); renderForm();
    }));
    area.querySelectorAll(".rb-del-tgt").forEach((el) => el.addEventListener("click", (ev) => {
      f.groups[Number(ev.target.dataset.gi)].targets.splice(Number(ev.target.dataset.ti), 1); invalidatePreview(); renderForm();
    }));
    area.querySelectorAll(".rb-tgt").forEach((el) => el.addEventListener("change", (ev) => {
      f.groups[Number(ev.target.dataset.gi)].targets[Number(ev.target.dataset.ti)][ev.target.dataset.k] = ev.target.value;
      invalidatePreview();
      if (ev.target.dataset.k === "weight") renderForm();
    }));
  }

  function bindCommonInputs() {
    const area = document.getElementById("rb-form-area");
    area.querySelectorAll(".rb-inp").forEach((el) => {
      el.addEventListener("change", (ev) => {
        const key = ev.target.dataset.key;
        state.form[key] = ev.target.value;
        invalidatePreview();
        if (state.mode === "edit_phase" || state.mode === "edit_form" || state.mode === "switch_pool") {
          renderForm();
        }
      });
    });
    area.querySelectorAll(".rb-date").forEach((el) => {
      el.addEventListener("change", (ev) => {
        const key = ev.target.dataset.key;
        state.form[key] = displayToIsoDate(ev.target.value);
        invalidatePreview();
        if (state.mode === "edit_phase" || state.mode === "edit_form") {
          renderForm();
        }
      });
    });
    const fq = document.getElementById("f-quarterly");
    if (fq) fq.addEventListener("change", (ev) => { state.form.isQuarterly = ev.target.value === "true"; invalidatePreview(); });
    area.querySelectorAll(".org-chip").forEach((el) => el.addEventListener("click", (ev) => {
      if (state.submitted || state.sending) return;
      const id = ev.currentTarget.dataset.org;
      const set = new Set((state.form.orgIds || []).map(String));
      if (set.has(id)) set.delete(id); else set.add(id);
      state.form.orgIds = Array.from(set);
      invalidatePreview();
      renderAlerts();
      renderForm();
    }));
  }

  function buildFriendlyPreviewLines(serverLines) {
    const f = state.form;
    if (state.mode === "switch_pool") {
      return [
        `Pool: ${formatNamed(f.poolName, f.poolId) || "Chưa chọn"}`,
        `Nhân viên: ${formatNamed(f.employeeName, f.employeeId) || "Chưa chọn"}`,
        `Vai trò: ${ROLE_LABELS[f.role] || f.role}`,
        `Người mới: ${f.newPersonId ? formatNamed(f.newPersonName, f.newPersonId) : "Bỏ ủy quyền"}`,
      ];
    }
    if (state.mode === "create_phase" || state.mode === "edit_phase" || state.mode === "edit_form") {
      const lines = [];
      const titleName = formatNamed(f.name || curVal("name"), f.id);
      if (titleName) lines.push(`Tên: ${titleName}`);
      if (f.startDate || f.endDate) {
        lines.push(`Thời gian: ${isoToDisplayDate(f.startDate) || "-"} → ${isoToDisplayDate(f.endDate) || "-"}`);
      }
      if (state.mode === "create_phase") {
        lines.push(`Theo quý: ${f.isQuarterly ? "Có" : "Không"}`);
      }
      if (f.status) lines.push(`Trạng thái: ${statusLabel(f.status)}`);
      if (f.orgIds && f.orgIds.length) lines.push(`Đơn vị: ${formatOrgList(f.orgIds)}`);
      if (state.mode === "edit_phase" && (f.quarterStartDate || f.quarterEndDate)) {
        lines.push(`Thời gian quý: ${isoToDisplayDate(f.quarterStartDate) || "-"} → ${isoToDisplayDate(f.quarterEndDate) || "-"}`);
      }
      return lines;
    }
    const header = [
      `Biểu mẫu: ${formatNamed(f.name, "") || "Chưa nhập"}`,
      `Kỳ đánh giá: ${getPhaseLabel(f.checkPhaseId) || "Chưa chọn"}`,
      `Loại biểu mẫu: ${getFormTypeLabel(f.formType)}`,
      `Luồng đánh giá: ${getStreamLabel(f.reviewStreamCode)}`,
      `Thời gian: ${isoToDisplayDate(f.startDate) || "-"} → ${isoToDisplayDate(f.endDate) || "-"}`,
      `Đơn vị: ${formatOrgList(f.orgIds) || "Chưa chọn"}`,
    ];
    return header.concat(Array.isArray(serverLines) ? serverLines : []);
  }

  async function validateAndPreview() {
    if (state.submitted || state.sending) return;
    document.querySelectorAll("#rb-form-area .rb-date").forEach((el) => {
      state.form[el.dataset.key] = displayToIsoDate(el.value);
    });
    const f = state.form;
    const phase = state.checkPhases.find((p) => String(p.id) === String(f.checkPhaseId));
    const payload = Object.assign({ mode: state.mode }, f, {
      year: String(f.year ?? "").trim(),
      orgIds: Array.isArray(f.orgIds) ? f.orgIds.join(",") : String(f.orgIds || ""),
      quarterStartDate: String(f.quarterStartDate || "").trim(),
      quarterEndDate: String(f.quarterEndDate || "").trim(),
      phaseStartDate: phase ? phase.startDate : "",
      phaseEndDate: phase ? phase.endDate : "",
      checkPhases: state.checkPhases,
      orgUnits: state.orgUnits,
      reviewStreams: state.rawReviewStreams,
      formTypeOptions: state.rawFormTypeOptions,
    });
    try {
      const res = await callTool("ilvg_build_form_config", payload);
      state.lastValidation = res;
      const selErrs = getSelectionErrors();
      renderAlerts();
      if (res && res.valid && !selErrs.length && !isUnsupportedCreateFormSelection() && (state.mode !== "create_form" || (f.formType && f.reviewStreamCode))) {
        const lines = buildFriendlyPreviewLines(res.summaryLines)
          .map((l) => `<div>• ${esc(l)}</div>`)
          .join("");
        document.getElementById("rb-preview-area").innerHTML =
          `<div class="banner banner-ok"><strong>Bản xem trước hợp lệ (sẵn sàng xác nhận):</strong>${lines}</div>`;
        document.getElementById("rb-confirm").disabled = false;
        document.getElementById("rb-status").textContent = "Đã kiểm tra hợp lệ — bấm Xác nhận để thực hiện";
      } else {
        document.getElementById("rb-preview-area").innerHTML = "";
        document.getElementById("rb-confirm").disabled = true;
        document.getElementById("rb-status").textContent = "Có lỗi cần chỉnh sửa";
      }
    } catch (_e) {
      showToast("Không gọi được công cụ kiểm tra cấu hình.", true);
    }
  }

  function syncMailTargets() {
    if (Array.isArray(state.mailTargets) && state.mailTargets.length) {
      quickMail.setTargets(state.mailTargets);
      return;
    }
    const top = normTicketCode(state.ticketCode);
    quickMail.setTargets(top ? [{ ticketCode: top }] : []);
  }

  function applyData(data) {
    if (!data || typeof data !== "object") return;
    if (data.mode) state.mode = data.mode;
    if (data.ticketCode !== undefined) state.ticketCode = data.ticketCode;
    if (data.ticketId !== undefined) state.ticketId = data.ticketId;
    if (data.sdpBaseUrl) state.sdpBaseUrl = data.sdpBaseUrl;
    if (data.systemError !== undefined) state.systemError = String(data.systemError || "");
    if (Array.isArray(data.mailTargets)) state.mailTargets = data.mailTargets;
    if (Array.isArray(data.checkPhases)) state.checkPhases = data.checkPhases;
    if (Array.isArray(data.orgUnits)) state.orgUnits = data.orgUnits;
    if (Array.isArray(data.reviewStreams)) {
      state.rawReviewStreams = data.reviewStreams;
      state.reviewStreams = sanitizeCodeLabelList(data.reviewStreams, "name");
    }
    if (Array.isArray(data.formTypeOptions)) {
      state.rawFormTypeOptions = data.formTypeOptions;
      state.formTypeOptions = sanitizeCodeLabelList(data.formTypeOptions, "label");
    }
    if (Array.isArray(data.warnings)) state.warnings = data.warnings;
    if (data.current && typeof data.current === "object") state.current = Object.assign({}, data.current);
    const hasPrefillFt = Boolean(
      data.prefill &&
      data.prefill.formType !== undefined &&
      data.prefill.formType !== null &&
      String(data.prefill.formType).trim() !== ""
    );
    const hasPrefillStream = Boolean(
      data.prefill &&
      data.prefill.reviewStreamCode !== undefined &&
      data.prefill.reviewStreamCode !== null &&
      String(data.prefill.reviewStreamCode).trim() !== ""
    );
    if (data.prefill && typeof data.prefill === "object") {
      const merged = Object.assign({}, state.form, data.prefill);
      if (typeof merged.orgIds === "string") {
        merged.orgIds = merged.orgIds.split(",").map((s) => s.trim()).filter(Boolean);
      }
      if (merged.year !== undefined) merged.year = String(merged.year);
      state.form = merged;
    }
    // Never auto-select 360NF / 360NF_WEIGHT when agent did not send them
    if (!hasPrefillFt) state.form.formType = "";
    if (!hasPrefillStream) state.form.reviewStreamCode = "";
    state.lastValidation = null;
    state.submitted = false;
    state.sending = false;
    renderTabs();
    renderAlerts();
    renderForm();
    syncMailTargets();
    document.getElementById("rb-preview-area").innerHTML = "";
    document.getElementById("rb-confirm").disabled = true;
  }

  document.querySelectorAll("#rb-tabs .pill").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (state.submitted || state.sending) return;
      state.mode = btn.dataset.mode;
      invalidatePreview();
      renderTabs();
      renderAlerts();
      renderForm();
    });
  });

  document.getElementById("rb-check").addEventListener("click", validateAndPreview);

  document.getElementById("rb-confirm").addEventListener("click", async () => {
    if (
      state.submitted ||
      state.sending ||
      !state.lastValidation ||
      !state.lastValidation.valid ||
      getSelectionErrors().length > 0 ||
      isUnsupportedCreateFormSelection() ||
      (state.mode === "create_form" && (!state.form.formType || !state.form.reviewStreamCode))
    ) return;
    state.sending = true;
    document.getElementById("rb-confirm").disabled = true;
    document.getElementById("rb-check").disabled = true;
    renderForm();

    const f = state.form;
    const orgStr = Array.isArray(f.orgIds) ? f.orgIds.join(",") : String(f.orgIds || "");
    const modeLabel = {
      create_phase: "tạo kỳ đánh giá",
      create_form: "tạo biểu mẫu đánh giá",
      edit_phase: "sửa kỳ đánh giá",
      edit_form: "sửa biểu mẫu đánh giá",
      switch_pool: "đổi người đánh giá trong pool KPI",
    }[state.mode] || "cập nhật QTNS";

    // Build human-readable message using business names and dd/MM/yyyy (no raw API codes)
    let shortMsg = "";
    if (state.mode === "edit_phase" || state.mode === "edit_form") {
      const changes = [];
      if (f.name) changes.push(`tên "${f.name}"`);
      if (f.description) changes.push(`mô tả "${f.description}"`);
      if (f.startDate) changes.push(`ngày bắt đầu ${isoToDisplayDate(f.startDate)}`);
      if (f.endDate) changes.push(`ngày kết thúc ${isoToDisplayDate(f.endDate)}`);
      if (f.status) changes.push(`trạng thái ${statusLabel(f.status)}`);
      if (state.mode === "edit_phase") {
        if (orgStr) changes.push(`đơn vị ${formatOrgList(f.orgIds)}`);
        if (f.quarterStartDate || f.quarterEndDate) {
          changes.push(`thời gian quý ${isoToDisplayDate(f.quarterStartDate) || "-"} → ${isoToDisplayDate(f.quarterEndDate) || "-"}`);
        }
      }
      const noun = state.mode === "edit_phase" ? "kỳ đánh giá" : "biểu mẫu đánh giá";
      const targetName = formatNamed(curVal("name") || f.name, f.id);
      shortMsg = `Đồng ý sửa ${noun} ${targetName}: ${changes.length ? changes.join(", ") : "không có thay đổi"}.`;
    } else if (state.mode === "switch_pool") {
      const roleDisp = ROLE_LABELS[f.role] || f.role;
      const poolDisp = formatNamed(f.poolName, f.poolId);
      const empDisp = formatNamed(f.employeeName, f.employeeId);
      const newDisp = f.newPersonId
        ? formatNamed(f.newPersonName, f.newPersonId)
        : (f.role === "nguoi_uy_quyen" ? "bỏ ủy quyền" : "(chưa có)");
      shortMsg = `Đồng ý đổi ${roleDisp} trong pool ${poolDisp} cho nhân viên ${empDisp} thành ${newDisp}.`;
    } else if (state.mode === "create_form") {
      const phaseDisp = getPhaseLabel(f.checkPhaseId);
      const ftDisp = getFormTypeLabel(f.formType);
      const stDisp = getStreamLabel(f.reviewStreamCode);
      const parts = [formatNamed(f.name, f.id)];
      if (phaseDisp) parts.push(`kỳ ${phaseDisp}`);
      parts.push(`loại ${ftDisp}`);
      parts.push(`luồng ${stDisp}`);
      parts.push(`${isoToDisplayDate(f.startDate) || "-"} → ${isoToDisplayDate(f.endDate) || "-"}`);
      shortMsg = `Đồng ý ${modeLabel}: ${parts.join(", ")}.`;
    } else {
      shortMsg = `Đồng ý ${modeLabel}: ${formatNamed(f.name, f.id)} (${isoToDisplayDate(f.startDate) || "-"} → ${isoToDisplayDate(f.endDate) || "-"}).`;
    }

    // Keep raw IDs, codes, yyyy-MM-dd dates and formConfig strictly inside structuredContent
    await updateModelContext(
      `Technician đã xác nhận ${modeLabel}: ${formatNamed(f.name || f.poolName, f.poolId || f.id)}`,
      {
        confirmed: true,
        mode: state.mode,
        ticketCode: state.ticketCode,
        fields: {
          id: f.id,
          name: f.name,
          description: f.description,
          checkPhaseId: f.checkPhaseId,
          formType: f.formType,
          reviewStreamCode: f.reviewStreamCode,
          year: String(f.year ?? "").trim(),
          startDate: f.startDate,
          endDate: f.endDate,
          quarterStartDate: String(f.quarterStartDate || "").trim(),
          quarterEndDate: String(f.quarterEndDate || "").trim(),
          isQuarterly: f.isQuarterly,
          status: f.status,
          orgIds: orgStr,
          poolId: f.poolId,
          employeeId: f.employeeId,
          role: f.role,
          newPersonId: f.newPersonId,
        },
        formConfig: state.lastValidation.formConfig || "",
      }
    );
    const ok = await sendMessage(shortMsg);
    state.sending = false;
    if (ok) {
      state.submitted = true;
      document.getElementById("rb-status").textContent = "Đã gửi xác nhận";
    } else {
      document.getElementById("rb-confirm").disabled = false;
      document.getElementById("rb-check").disabled = false;
    }
    renderForm();
  });

  window.ILVGMcpApp.init({
    appName: "ilvg-review-builder",
    onToolInput: (args) => { if (args && typeof args === "object") applyData(args); },
    onToolResult: (data) => applyData(data),
  });
})();
"""


def render_review_builder() -> str:
    return build_mcp_app_html("Quản lý đánh giá QTNS", _BODY, _CSS, _JS, enable_quick_mail=True)
