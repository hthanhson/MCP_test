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

_JS = """
(function () {
  const { esc, sdpTicketUrl, openLink, callTool, sendMessage, updateModelContext, showToast, setErrors } = window.ILVGMcpApp;
  let state = {
    mode: "create_form",
    ticketCode: "",
    ticketId: "",
    sdpBaseUrl: "",
    systemError: "",
    checkPhases: [],
    orgUnits: [],
    reviewStreams: [
      { code: "0NF", name: "0 Level" },
      { code: "1NF", name: "1 Level" },
      { code: "2NF", name: "2 Level" },
      { code: "360NF", name: "Đánh giá 360" },
      { code: "360NF_WEIGHT", name: "360 - Tỷ trọng" },
    ],
    warnings: [],
    form: {
      id: "",
      name: "",
      description: "",
      checkPhaseId: "",
      formType: "360NF",
      reviewStreamCode: "360NF_WEIGHT",
      year: new Date().getFullYear(),
      startDate: "",
      endDate: "",
      isQuarterly: false,
      status: "",
      orgIds: [],
      simpleConfigs: [{ weight: "N/A", vi: "Không áp dụng", en: "Not applicable" }],
      groups: [],
      poolId: "",
      employeeId: "",
      role: "nguoi_danh_gia",
      newPersonId: "",
      currentPersonLabel: "",
    },
    lastValidation: null,
  };

  function invalidatePreview() {
    state.lastValidation = null;
    document.getElementById("rb-confirm").disabled = true;
    document.getElementById("rb-preview-area").innerHTML = "";
    document.getElementById("rb-status").textContent = "Đã chỉnh sửa — bấm Kiểm tra & Xem trước";
  }

  function sumWeights(arr, key) {
    return (arr || []).reduce((acc, it) => {
      const n = Number(String(it[key] ?? "").replace(",", "."));
      return acc + (Number.isFinite(n) ? n : 0);
    }, 0);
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
    if (state.lastValidation) {
      if (state.lastValidation.errors && state.lastValidation.errors.length) {
        state.lastValidation.errors.forEach((e) => iconErrs.push(e));
        parts.push(`<div class="banner banner-err"><strong>Chưa hợp lệ:</strong>${state.lastValidation.errors.map((e) => `<div>• ${esc(e)}</div>`).join("")}</div>`);
      }
      if (state.lastValidation.warnings && state.lastValidation.warnings.length) {
        parts.push(`<div class="banner banner-warn"><strong>Lưu ý:</strong>${state.lastValidation.warnings.map((w) => `<div>• ${esc(w)}</div>`).join("")}</div>`);
      }
    }
    setErrors(iconErrs);
    document.getElementById("rb-alerts").innerHTML = parts.join("");
  }

  function renderOrgSelector() {
    if (!state.orgUnits.length) {
      return `<input type="text" class="input" id="f-orgids-text" value="${esc((state.form.orgIds || []).join(","))}" placeholder="ID đơn vị cấp 2, cách nhau dấu phẩy (vd: 45002501)" />`;
    }
    const sel = new Set((state.form.orgIds || []).map(String));
    return `<div class="org-chips">${state.orgUnits.map((o) => {
      const id = String(o.organization_id);
      const act = sel.has(id);
      return `<button type="button" class="org-chip ${act ? "active" : ""}" data-org="${esc(id)}">${act ? "✓ " : ""}${esc(o.organization_name)} (${esc(id)})</button>`;
    }).join("")}</div>`;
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

    if (state.mode === "switch_pool") {
      area.innerHTML = `<div class="card"><div class="grid-2">
        <div class="field"><label>ID Pool đánh giá</label><input class="input rb-inp" data-key="poolId" value="${esc(f.poolId)}" placeholder="vd: 102" /></div>
        <div class="field"><label>Mã nhân viên được đánh giá (uid)</label><input class="input rb-inp" data-key="employeeId" value="${esc(f.employeeId)}" placeholder="vd: VG012345" /></div>
        <div class="field"><label>Vai trò cần đổi</label>
          <select class="select rb-inp" data-key="role">
            <option value="nguoi_danh_gia" ${f.role === "nguoi_danh_gia" ? "selected" : ""}>Người đánh giá (QLTT)</option>
            <option value="nguoi_phe_duyet" ${f.role === "nguoi_phe_duyet" ? "selected" : ""}>Người phê duyệt (CBLĐ)</option>
            <option value="nguoi_uy_quyen" ${f.role === "nguoi_uy_quyen" ? "selected" : ""}>Người được ủy quyền (để trống người mới = bỏ)</option>
          </select>
        </div>
        <div class="field"><label>Mã nhân viên người mới (uid)</label><input class="input rb-inp" data-key="newPersonId" value="${esc(f.newPersonId)}" placeholder="vd: VG098765" /></div>
      </div></div>`;
      bindCommonInputs();
      return;
    }

    if (state.mode === "create_phase") {
      area.innerHTML = `<div class="card">
        <div class="grid-2">
          <div class="field"><label>Tên kỳ đánh giá</label><input class="input rb-inp" data-key="name" value="${esc(f.name)}" placeholder="vd: Kỳ đánh giá Q1/2027" /></div>
          <div class="field"><label>Đánh giá theo quý?</label>
            <select class="select" id="f-quarterly">
              <option value="false" ${!f.isQuarterly ? "selected" : ""}>Không</option>
              <option value="true" ${f.isQuarterly ? "selected" : ""}>Có</option>
            </select>
          </div>
          <div class="field"><label>Ngày bắt đầu (yyyy-MM-dd)</label><input type="date" class="input rb-inp" data-key="startDate" value="${esc(f.startDate)}" /></div>
          <div class="field"><label>Ngày kết thúc (yyyy-MM-dd)</label><input type="date" class="input rb-inp" data-key="endDate" value="${esc(f.endDate)}" /></div>
        </div>
        <div class="field" style="margin-top:10px"><label>Đơn vị cấp 2 áp dụng</label>${renderOrgSelector()}</div>
        <div class="field" style="margin-top:10px"><label>Mô tả (tùy chọn)</label><textarea class="textarea rb-inp" data-key="description">${esc(f.description)}</textarea></div>
      </div>`;
      bindCommonInputs();
      return;
    }

    if (state.mode === "edit_phase" || state.mode === "edit_form") {
      const noun = state.mode === "edit_phase" ? "kỳ đánh giá" : "biểu mẫu";
      area.innerHTML = `<div class="card">
        <div class="grid-2">
          <div class="field"><label>ID ${noun}</label><input class="input rb-inp" data-key="id" value="${esc(f.id)}" placeholder="Lấy từ danh sách ${noun}" /></div>
          <div class="field"><label>Trạng thái (QTNS không xóa được, sẽ tắt)</label>
            <select class="select rb-inp" data-key="status">
              <option value="" ${!f.status ? "selected" : ""}>Giữ nguyên</option>
              <option value="bat" ${f.status === "bat" ? "selected" : ""}>Bật (kích hoạt)</option>
              <option value="tat" ${f.status === "tat" ? "selected" : ""}>Tắt (vô hiệu hóa)</option>
            </select>
          </div>
          <div class="field"><label>Tên mới (để trống = giữ nguyên)</label><input class="input rb-inp" data-key="name" value="${esc(f.name)}" /></div>
          <div class="field"><label>Mô tả mới (để trống = giữ nguyên)</label><input class="input rb-inp" data-key="description" value="${esc(f.description)}" /></div>
          <div class="field"><label>Ngày bắt đầu mới</label><input type="date" class="input rb-inp" data-key="startDate" value="${esc(f.startDate)}" /></div>
          <div class="field"><label>Ngày kết thúc mới (gia hạn)</label><input type="date" class="input rb-inp" data-key="endDate" value="${esc(f.endDate)}" /></div>
        </div>
      </div>`;
      bindCommonInputs();
      return;
    }

    // create_form
    const phaseOpts = state.checkPhases.map((p) =>
      `<option value="${esc(p.id)}" ${String(f.checkPhaseId) === String(p.id) ? "selected" : ""}>#${esc(p.id)} · ${esc(p.name)} (${esc(p.startDate)} → ${esc(p.endDate)})</option>`
    ).join("");
    const streamOpts = state.reviewStreams.map((s) =>
      `<option value="${esc(s.code)}" ${f.reviewStreamCode === s.code ? "selected" : ""}>${esc(s.name)} (${esc(s.code)})</option>`
    ).join("");

    let configHtml = "";
    if (f.formType === "OFF") {
      configHtml = `<div class="banner banner-info" style="margin-top:8px">Loại OFF không cần cấu hình đầu mục hay thang điểm.</div>`;
    } else if (f.formType === "360NF" && f.reviewStreamCode === "360NF") {
      configHtml = `<div class="group-card">
        <div class="group-head"><strong>Thang điểm 360NF</strong><button type="button" class="btn btn-sm" id="rb-add-simple">+ Thêm mức điểm</button></div>
        <div class="sub-list">${(f.simpleConfigs || []).map((c, ci) =>
          `<div class="sub-row">
            <input class="input input-sm rb-simple" data-ci="${ci}" data-k="vi" value="${esc(c.vi)}" placeholder="Nội dung tiếng Việt" />
            <input class="input input-sm rb-simple" data-ci="${ci}" data-k="en" value="${esc(c.en)}" placeholder="Nội dung tiếng Anh" />
            <input class="input input-sm rb-simple" data-ci="${ci}" data-k="weight" value="${esc(c.weight)}" placeholder="Điểm" />
            <button type="button" class="btn btn-sm btn-danger rb-del-simple" data-ci="${ci}">×</button>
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
          <button type="button" class="btn btn-sm" id="rb-add-group">+ Thêm đầu mục lớn</button>
        </div>
        ${(f.groups || []).map((g, gi) => {
          const tTotal = is360W ? sumWeights(g.targets, "weight") : null;
          const tOk = tTotal === null || (g.targets || []).length === 0 || Math.abs(tTotal - 100) < 0.01;
          return `<div class="group-card">
            <div class="group-head">
              <strong>Đầu mục #${gi + 1}</strong>
              <button type="button" class="btn btn-sm btn-danger rb-del-group" data-gi="${gi}">Xóa đầu mục</button>
            </div>
            <div class="grid-3">
              <div class="field"><label>Tên (Việt)</label><input class="input input-sm rb-g" data-gi="${gi}" data-k="nameVi" value="${esc(g.nameVi)}" /></div>
              <div class="field"><label>Tên (Anh)</label><input class="input input-sm rb-g" data-gi="${gi}" data-k="nameEn" value="${esc(g.nameEn)}" /></div>
              <div class="field"><label>Tỷ trọng (%)</label><input class="input input-sm rb-g" data-gi="${gi}" data-k="groupWeight" value="${esc(g.groupWeight)}" /></div>
            </div>
            <div style="margin-top:8px">
              <div class="group-head" style="margin-bottom:4px">
                <span class="muted" style="font-size:11.5px;font-weight:600">Thang điểm (${(g.configs || []).length} mức)</span>
                <button type="button" class="btn btn-sm rb-add-cfg" data-gi="${gi}">+ Mức điểm</button>
              </div>
              <div class="sub-list">${(g.configs || []).map((c, ci) =>
                `<div class="sub-row">
                  <input class="input input-sm rb-cfg" data-gi="${gi}" data-ci="${ci}" data-k="vi" value="${esc(c.vi)}" placeholder="Mô tả Việt" />
                  <input class="input input-sm rb-cfg" data-gi="${gi}" data-ci="${ci}" data-k="en" value="${esc(c.en)}" placeholder="Mô tả Anh" />
                  <input class="input input-sm rb-cfg" data-gi="${gi}" data-ci="${ci}" data-k="weight" value="${esc(c.weight)}" placeholder="Điểm" />
                  <button type="button" class="btn btn-sm btn-danger rb-del-cfg" data-gi="${gi}" data-ci="${ci}">×</button>
                </div>`
              ).join("")}</div>
            </div>
            ${is360W ? `<div style="margin-top:8px">
              <div class="group-head" style="margin-bottom:4px">
                <span class="muted" style="font-size:11.5px;font-weight:600">Tiêu chí — Tổng trọng số: <span style="color:${tOk ? "var(--ok-fg)" : "var(--err-fg)"}">${Number((tTotal || 0).toFixed(4))}%</span> / 100%</span>
                <button type="button" class="btn btn-sm rb-add-tgt" data-gi="${gi}">+ Tiêu chí</button>
              </div>
              <div class="sub-list">${(g.targets || []).map((t, ti) =>
                `<div class="sub-row">
                  <input class="input input-sm rb-tgt" data-gi="${gi}" data-ti="${ti}" data-k="nameVi" value="${esc(t.nameVi)}" placeholder="Tiêu chí Việt" />
                  <input class="input input-sm rb-tgt" data-gi="${gi}" data-ti="${ti}" data-k="nameEn" value="${esc(t.nameEn)}" placeholder="Tiêu chí Anh" />
                  <input class="input input-sm rb-tgt" data-gi="${gi}" data-ti="${ti}" data-k="weight" value="${esc(t.weight)}" placeholder="%" />
                  <button type="button" class="btn btn-sm btn-danger rb-del-tgt" data-gi="${gi}" data-ti="${ti}">×</button>
                </div>`
              ).join("")}</div>
            </div>` : ""}
          </div>`;
        }).join("")}
      </div>`;
    }

    area.innerHTML = `<div class="card">
      <div class="grid-2">
        <div class="field"><label>Tên biểu mẫu</label><input class="input rb-inp" data-key="name" value="${esc(f.name)}" placeholder="vd: Biểu mẫu 360 KPI Q1/2027" /></div>
        <div class="field"><label>Kỳ đánh giá</label>
          ${state.checkPhases.length
            ? `<select class="select rb-inp" data-key="checkPhaseId"><option value="">-- Chọn kỳ --</option>${phaseOpts}</select>`
            : `<input class="input rb-inp" data-key="checkPhaseId" value="${esc(f.checkPhaseId)}" placeholder="ID kỳ đánh giá" />`}
        </div>
        <div class="field"><label>Loại biểu mẫu</label>
          <select class="select" id="f-formtype">
            <option value="OFF" ${f.formType === "OFF" ? "selected" : ""}>OFF</option>
            <option value="NV" ${f.formType === "NV" ? "selected" : ""}>NV</option>
            <option value="LD" ${f.formType === "LD" ? "selected" : ""}>LD</option>
            <option value="360NF" ${f.formType === "360NF" ? "selected" : ""}>360NF</option>
          </select>
        </div>
        <div class="field"><label>Luồng đánh giá</label>
          <select class="select" id="f-stream">${streamOpts}</select>
        </div>
        <div class="field"><label>Năm</label><input type="number" class="input rb-inp" data-key="year" value="${esc(f.year)}" /></div>
        <div class="field"><label>Thời gian (bắt đầu → kết thúc)</label>
          <div style="display:flex;gap:6px">
            <input type="date" class="input rb-inp" data-key="startDate" value="${esc(f.startDate)}" style="flex:1" />
            <input type="date" class="input rb-inp" data-key="endDate" value="${esc(f.endDate)}" style="flex:1" />
          </div>
        </div>
      </div>
      <div class="field" style="margin-top:10px"><label>Đơn vị áp dụng</label>${renderOrgSelector()}</div>
      ${configHtml}
    </div>`;

    bindCommonInputs();
    const ft = document.getElementById("f-formtype");
    if (ft) ft.addEventListener("change", (ev) => { f.formType = ev.target.value; invalidatePreview(); renderForm(); });
    const fs = document.getElementById("f-stream");
    if (fs) fs.addEventListener("change", (ev) => { f.reviewStreamCode = ev.target.value; invalidatePreview(); renderForm(); });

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
        state.form[ev.target.dataset.key] = ev.target.value;
        invalidatePreview();
      });
    });
    const fq = document.getElementById("f-quarterly");
    if (fq) fq.addEventListener("change", (ev) => { state.form.isQuarterly = ev.target.value === "true"; invalidatePreview(); });
    const fo = document.getElementById("f-orgids-text");
    if (fo) fo.addEventListener("change", (ev) => {
      state.form.orgIds = ev.target.value.split(",").map((s) => s.trim()).filter(Boolean);
      invalidatePreview();
    });
    area.querySelectorAll(".org-chip").forEach((el) => el.addEventListener("click", (ev) => {
      const id = ev.currentTarget.dataset.org;
      const set = new Set((state.form.orgIds || []).map(String));
      if (set.has(id)) set.delete(id); else set.add(id);
      state.form.orgIds = Array.from(set);
      invalidatePreview();
      renderForm();
    }));
  }

  async function validateAndPreview() {
    const f = state.form;
    const phase = state.checkPhases.find((p) => String(p.id) === String(f.checkPhaseId));
    const payload = Object.assign({ mode: state.mode }, f, {
      year: String(f.year ?? "").trim(),
      orgIds: Array.isArray(f.orgIds) ? f.orgIds.join(",") : String(f.orgIds || ""),
      phaseStartDate: phase ? phase.startDate : "",
      phaseEndDate: phase ? phase.endDate : "",
    });
    try {
      const res = await callTool("ilvg_build_form_config", payload);
      state.lastValidation = res;
      renderAlerts();
      if (res && res.valid) {
        const lines = (res.summaryLines || []).map((l) => `<div>• ${esc(l)}</div>`).join("");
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

  function applyData(data) {
    if (!data || typeof data !== "object") return;
    if (data.mode) state.mode = data.mode;
    if (data.ticketCode !== undefined) state.ticketCode = data.ticketCode;
    if (data.ticketId !== undefined) state.ticketId = data.ticketId;
    if (data.sdpBaseUrl) state.sdpBaseUrl = data.sdpBaseUrl;
    if (data.systemError !== undefined) state.systemError = String(data.systemError || "");
    if (Array.isArray(data.checkPhases)) state.checkPhases = data.checkPhases;
    if (Array.isArray(data.orgUnits)) state.orgUnits = data.orgUnits;
    if (Array.isArray(data.reviewStreams) && data.reviewStreams.length) state.reviewStreams = data.reviewStreams;
    if (Array.isArray(data.warnings)) state.warnings = data.warnings;
    if (data.prefill && typeof data.prefill === "object") {
      const merged = Object.assign({}, state.form, data.prefill);
      if (typeof merged.orgIds === "string") {
        merged.orgIds = merged.orgIds.split(",").map((s) => s.trim()).filter(Boolean);
      }
      state.form = merged;
    }
    state.lastValidation = null;
    renderTabs();
    renderAlerts();
    renderForm();
    document.getElementById("rb-preview-area").innerHTML = "";
    document.getElementById("rb-confirm").disabled = true;
  }

  document.querySelectorAll("#rb-tabs .pill").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.mode = btn.dataset.mode;
      invalidatePreview();
      renderTabs();
      renderAlerts();
      renderForm();
    });
  });

  document.getElementById("rb-check").addEventListener("click", validateAndPreview);

  document.getElementById("rb-confirm").addEventListener("click", async () => {
    if (!state.lastValidation || !state.lastValidation.valid) return;
    const f = state.form;
    const modeLabel = {
      create_phase: "tạo kỳ đánh giá",
      create_form: "tạo biểu mẫu đánh giá",
      edit_phase: "sửa kỳ đánh giá",
      edit_form: "sửa biểu mẫu đánh giá",
      switch_pool: "đổi người đánh giá trong pool KPI",
    }[state.mode] || "cập nhật QTNS";
    // Keep formConfig strictly inside structuredContent so the technician chat stays clean (no raw JSON shown)
    await updateModelContext(
      `Technician đã xác nhận ${modeLabel}: ${f.name || f.poolId || f.id}`,
      {
        confirmed: true,
        mode: state.mode,
        ticketCode: state.ticketCode,
        fields: {
          id: f.id, name: f.name, description: f.description,
          checkPhaseId: f.checkPhaseId, formType: f.formType,
          reviewStreamCode: f.reviewStreamCode, year: f.year,
          startDate: f.startDate, endDate: f.endDate,
          isQuarterly: f.isQuarterly, status: f.status,
          orgIds: (f.orgIds || []).join(","),
          poolId: f.poolId, employeeId: f.employeeId, role: f.role, newPersonId: f.newPersonId,
        },
        formConfig: state.lastValidation.formConfig || "",
      }
    );
    const shortMsg = state.mode === "switch_pool"
      ? `Đồng ý đổi ${f.role} trong pool #${f.poolId} cho nhân viên ${f.employeeId} thành ${f.newPersonId || "(bỏ ủy quyền)"}.`
      : `Đồng ý ${modeLabel}: ${f.name || ("#" + f.id)} (${f.startDate || "-"} → ${f.endDate || "-"}).`;
    await sendMessage(shortMsg);
  });

  window.ILVGMcpApp.init({
    appName: "ilvg-review-builder",
    onToolInput: (args) => { if (args && typeof args === "object") applyData(args); },
    onToolResult: (data) => applyData(data),
  });
})();
"""


def render_review_builder() -> str:
    return build_mcp_app_html("Quản lý đánh giá QTNS", _BODY, _CSS, _JS)
