"""Built-in Copilot Studio Host Test Console at GET /preview (mock presets stay ONLY here, never on /mcp)."""


def render_preview_host() -> str:
    return r"""<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>ILVG MCP Apps — Host Test Console</title>
  <style>
    * { box-sizing: border-box; }
    body { margin: 0; font-family: "Segoe UI", system-ui, sans-serif; background: #f3f4f6; color: #1f2328; }
    body.dark { background: #141518; color: #eef0f3; }
    .topbar {
      display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;
      padding: 10px 16px; background: #ffffff; border-bottom: 1px solid #d8dee4;
    }
    body.dark .topbar { background: #1e1f22; border-color: #3a3d45; }
    .brand { font-weight: 700; font-size: 14px; }
    .controls { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
    .presets { display: flex; gap: 6px; align-items: center; flex-wrap: wrap; }
    select, button, textarea {
      font: inherit; font-size: 12.5px; padding: 6px 10px; border-radius: 6px;
      border: 1px solid #c1c8d0; background: #fff; color: #1f2328;
    }
    button { cursor: pointer; }
    button.preset-active { background: #e8f1fb; border-color: #0f6cbd; color: #0f6cbd; font-weight: 600; }
    body.dark button.preset-active { background: #1f334a; border-color: #5ea6ee; color: #8ec5ff; }
    body.dark select, body.dark button, body.dark textarea { background: #26282c; color: #eef0f3; border-color: #4d515b; }
    button.primary { background: #0f6cbd; color: #fff; border-color: #0f6cbd; font-weight: 600; }
    .layout { display: grid; grid-template-columns: 1fr 360px; gap: 14px; padding: 14px; }
    .layout.fullscreen { grid-template-columns: 1fr; }
    @media (max-width: 960px) { .layout { grid-template-columns: 1fr; } }
    .stage, .side-panel {
      background: #fff; border: 1px solid #d8dee4; border-radius: 10px; overflow: hidden;
      box-shadow: 0 1px 3px rgba(0,0,0,0.06);
    }
    body.dark .stage, body.dark .side-panel { background: #1e1f22; border-color: #3a3d45; }
    .stage-head {
      padding: 8px 12px; background: #f6f8fa; border-bottom: 1px solid #d8dee4;
      font-size: 12px; color: #59636e; display: flex; justify-content: space-between;
    }
    body.dark .stage-head { background: #26282c; border-color: #3a3d45; color: #b0b7c3; }
    iframe { width: 100%; border: none; display: block; min-height: 420px; background: transparent; }
    .side-panel { display: flex; flex-direction: column; max-height: 82vh; }
    .args-box { padding: 10px; border-bottom: 1px solid #d8dee4; }
    body.dark .args-box { border-color: #3a3d45; }
    .args-box textarea {
      width: 100%; height: 150px; resize: vertical;
      font-family: ui-monospace, Consolas, monospace; font-size: 11px;
    }
    .log-body { padding: 10px; overflow-y: auto; font-family: ui-monospace, Consolas, monospace; font-size: 11px; flex: 1; }
    .log-item { padding: 6px; margin-bottom: 6px; border-radius: 6px; background: #f6f8fa; border-left: 3px solid #0f6cbd; word-break: break-word; }
    body.dark .log-item { background: #26282c; }
    .log-item.in { border-left-color: #137333; }
    .log-item.msg { border-left-color: #b45309; }
    .log-item.err { border-left-color: #b42318; }
  </style>
</head>
<body>
  <div class="topbar">
    <div class="brand">ILVG MCP Apps · Host Test Console</div>
    <div class="controls">
      <select id="tool-select">
        <option value="ilvg_ticket_queue">1. Danh sách ticket ILVG (ilvg_ticket_queue)</option>
        <option value="ilvg_permission_preview">2. Xem trước phân quyền QTNS (ilvg_permission_preview)</option>
        <option value="ilvg_request_action_preview">3. Xử lý đơn ILVG (ilvg_request_action_preview)</option>
        <option value="ilvg_review_builder">4. Kỳ, Biểu mẫu &amp; Pool KPI (ilvg_review_builder)</option>
        <option value="ilvg_mail_preview">5. Xem &amp; gửi mail requester (ilvg_mail_preview)</option>
        <option value="ilvg_close_ticket">6. Đóng ticket SDP (ilvg_close_ticket)</option>
        <option value="ilvg_status_dashboard">7. Báo cáo kết quả (ilvg_status_dashboard)</option>
      </select>
      <div class="presets" id="preset-buttons"></div>
      <button type="button" class="primary" id="btn-load">Chạy Tool &amp; Render UI</button>
      <button type="button" id="btn-theme">Dark Mode</button>
      <button type="button" id="btn-clear-log">Xóa log</button>
    </div>
  </div>

  <div class="layout" id="layout">
    <div class="stage">
      <div class="stage-head">
        <span id="stage-info">Chưa load widget</span>
        <span>sandbox="allow-scripts allow-forms"</span>
      </div>
      <iframe id="app-frame" sandbox="allow-scripts allow-forms" title="MCP App Sandbox"></iframe>
    </div>
    <div class="side-panel">
      <div class="stage-head"><strong>Arguments JSON (dữ liệu test trên /preview)</strong></div>
      <div class="args-box">
        <textarea id="args-input" spellcheck="false"></textarea>
      </div>
      <div class="stage-head"><strong>Protocol Log (JSON-RPC postMessage)</strong></div>
      <div class="log-body" id="log-body"></div>
    </div>
  </div>

  <script>
    const MOCK_PRESETS = {
      ilvg_ticket_queue: [
        {
          label: "Đủ trạng thái",
          data: {
            title: "Danh sách ticket ILVG đang mở",
            pageSize: 15,
            totalCount: 32,
            hasMore: true,
            tickets: [
              { code: "900001", id: "100000000000001", subject: "Xin hủy đơn nghỉ phép", description: "Nhờ IT hủy 2 đơn nghỉ ngày 20/12 và 21/12", status: "Open", processStatus: "CHUA_XU_LY", priority: "High", dueBy: "2026-12-27 17:00", isOverdue: true, requesterName: "Nguyễn Văn A", requesterEmail: "a@example.com" },
              { code: "900002", id: "100000000000002", subject: "Phân quyền báo cáo QTNS", description: "Bị lỗi kết nối lần trước, cần thử lại", status: "In Progress", processStatus: "LOI", processDetail: "Hết phiên đăng nhập QTNS", requesterName: "Trần Thị B" },
              { code: "900003", id: "100000000000003", subject: "Lỗi hiển thị ảnh đại diện", description: "Ảnh đại diện không cập nhật sau khi đổi", status: "On Hold", processStatus: "CAN_BAN_XEM", processDetail: "Không thấy mã yêu cầu trong ticket", requesterName: "Lê Văn C", requesterEmail: "c@example.com" },
              { code: "900004", id: "100000000000004", subject: "Mở khóa giải trình công", description: "HR đã sửa kỳ công trên SAP", status: "Open", processStatus: "CHO_XAC_NHAN", processDetail: "Đang chờ xác nhận ở thẻ khác", requesterName: "Phạm Thị D" },
              { code: "900005", id: "100000000000005", subject: "Cấp quyền xem chấm công", description: "Đã gán quyền xong", status: "Resolved", processStatus: "DA_XU_LY", processDetail: "Đã gán quyền và gửi mail", requesterName: "Vũ Văn E", requesterEmail: "e@example.com" },
            ],
          },
        },
        {
          label: "Lỗi hệ thống",
          data: {
            title: "Danh sách ticket ILVG đang mở",
            systemError: "Phiên làm việc đã hết hạn (401). Vui lòng làm mới kết nối.",
            tickets: [],
          },
        },
      ],
      ilvg_permission_preview: [
        {
          label: "2 ticket mẫu",
          data: {
            mailTargets: [
              { ticketCode: "900010", requesterName: "Nguyễn Văn A", requesterEmail: "a@example.com" },
              { ticketCode: "900011", requesterName: "Trần Thị B", requesterEmail: "b@example.com" },
            ],
            tickets: [
              {
                ticketCode: "900010",
                ticketId: "100000000000010",
                decision: "SE_GAN",
                worklogMinutes: 10,
                sendEmail: true,
                items: [
                  { employeeName: "Nguyễn Văn A", employeeId: "VG001234", email: "a@example.com", title: "Chuyên viên HR", company: "Vingroup", roleName: "Quản trị chấm công", roleId: "104", orgName: "Khối CNTT", orgId: "45002501", approverName: "Lê Giám Đốc", approverLevel: "T3", approvalResult: "DAT", confidence: 96, reason: "Đủ phê duyệt đúng thẩm quyền.", plan: ["Gán quyền", "Ghi note", "Work log 10 phút", "Mail requester", "Resolved"] },
                ],
              },
              {
                ticketCode: "900011",
                ticketId: "100000000000011",
                decision: "CAN_BO_SUNG",
                worklogMinutes: 0,
                sendEmail: true,
                items: [
                  { employeeName: "Trần Thị B", employeeId: "VG005678", email: "b@example.com", roleName: "Quản trị lương", roleId: "205", orgName: "Khối Tài chính", orgId: "45002502", approverName: "Phạm Quản Lý", approverLevel: "T4", approvalResult: "KHONG_DAT", confidence: 72, reason: "Chưa đạt cấp phê duyệt tối thiểu T3.", suggestedApprover: "Nguyễn Phó TGĐ (T3)", minLevel: "T3", isLowTrust: true, plan: ["Mail xin bổ sung phê duyệt", "Ghi note lý do", "On Hold"], notes: ["Độ tin cậy thấp (72%), kiểm tra lại mail forward."] },
                ],
              },
            ],
          },
        },
      ],
      ilvg_request_action_preview: [
        {
          label: "Hợp lệ / ?",
          data: {
            mode: "cap_nhat_yeu_cau",
            summary: "Hủy và cập nhật yêu cầu nghỉ / sửa giờ công",
            mailTargets: [
              { ticketCode: "900020", requesterName: "Nguyễn Văn A", requesterEmail: "a@example.com" },
              { ticketCode: "900021", requesterName: "Lê Văn C", requesterEmail: "c@example.com" },
            ],
            requests: [
              { requestId: "7949117.1", ticketCode: "900020", ticketId: "100000000000020", employeeName: "Nguyễn Văn A", requestTypeId: "2", action: "Hủy", currentStatus: "Chờ duyệt", newProcessStatusId: "?", startDate: "20261220", endDate: "20261221", startTime: "083000", endTime: "173000" },
              { requestId: "7949118.1", ticketCode: "900020", ticketId: "100000000000020", employeeName: "Trần Thị B", requestTypeId: "5", action: "Cập nhật", currentStatus: "Đã duyệt", newProcessStatusId: "2", startDate: "20261222", endDate: "20261222", startTime: "080000", endTime: "170000" },
              { requestId: "7949119.1", ticketCode: "900021", ticketId: "100000000000021", employeeName: "Lê Văn C", requestTypeId: "13", action: "Cập nhật", currentStatus: "Đang xử lý", newProcessStatusId: "?" },
            ],
          },
        },
        {
          label: "Chặn lỗi",
          data: {
            mode: "cap_nhat_yeu_cau",
            ticketCode: "900022",
            requests: [
              { requestId: "8000001", requestTypeId: "2" },
              { requestId: "8000002", requestTypeId: "2", action: "Xóa" },
              { requestId: "8000003", requestTypeId: "?", action: "Cập nhật", newProcessStatusId: "9" },
              { requestId: "8000004", requestTypeId: "1", action: "Hủy" },
              { requestId: "8000005", requestTypeId: "20", action: "Cập nhật", newProcessStatusId: "6" },
            ],
          },
        },
        {
          label: "Mở khóa công",
          data: {
            mode: "mo_khoa_cong",
            ticketCode: "900023",
            ticketId: "100000000000023",
            summary: "Mở khóa giải trình công tháng 12",
            requests: [
              { requestId: "9001122", employeeName: "Nguyễn Văn A", action: "Mở khóa công", explainFrom: "01/12/2026", explainTo: "05/12/2026", currentStatus: "Đã khóa công" },
            ],
          },
        },
      ],
      ilvg_review_builder: [
        {
          label: "Tạo biểu mẫu",
          data: {
            mode: "create_form",
            ticketCode: "900030",
            ticketId: "100000000000030",
            checkPhases: [{ id: "512", name: "Kỳ đánh giá Q1/2027", startDate: "2027-01-01", endDate: "2027-03-31" }],
            orgUnits: [
              { organization_id: "45002501", organization_name: "Khối CNTT" },
              { organization_id: "45000010", organization_name: "Khối Nhân sự" },
            ],
            prefill: {
              name: "Biểu mẫu 360 KPI Q1/2027",
              checkPhaseId: "512",
              formType: "360NF",
              reviewStreamCode: "360NF_WEIGHT",
              year: "2027",
              startDate: "2027-01-01",
              endDate: "2027-03-31",
              orgIds: "45002501",
              groups: [
                {
                  nameVi: "Năng lực chuyên môn",
                  nameEn: "Professional Competency",
                  groupWeight: "100",
                  configs: [
                    { weight: "1", vi: "Cần cải thiện", en: "Needs improvement" },
                    { weight: "2", vi: "Đạt yêu cầu", en: "Meets expectations" },
                  ],
                  targets: [
                    { nameVi: "Chất lượng công việc", nameEn: "Work quality", weight: "60" },
                    { nameVi: "Đúng tiến độ", nameEn: "On-time delivery", weight: "40" },
                  ],
                },
              ],
            },
          },
        },
        {
          label: "Sửa kỳ",
          data: {
            mode: "edit_phase",
            ticketCode: "900031",
            orgUnits: [
              { organization_id: "45002501", organization_name: "Khối CNTT" },
              { organization_id: "45000010", organization_name: "Khối Nhân sự" },
            ],
            current: { name: "Kỳ đánh giá Q4/2026", startDate: "2026-10-01", endDate: "2026-12-20", status: "bat", orgIds: "45002501", quarterStartDate: "2026-10-01", quarterEndDate: "2026-12-31" },
            prefill: { id: "510", endDate: "2026-12-31", status: "tat", orgIds: "45002501,45000010" },
          },
        },
        {
          label: "Đổi pool",
          data: {
            mode: "switch_pool",
            ticketCode: "900032",
            current: { personId: "VG001111", personName: "Phạm Quản Lý Cũ" },
            prefill: { poolId: "102", employeeId: "VG001234", employeeName: "Nguyễn Văn A", role: "nguoi_danh_gia", newPersonId: "VG002222", newPersonName: "Trần Quản Lý Mới" },
          },
        },
      ],
      ilvg_mail_preview: [
        {
          label: "2 mail mẫu",
          data: {
            title: "Mail chờ gửi cho requester",
            mails: [
              { ticketCode: "900040", ticketId: "100000000000040", requesterName: "Nguyễn Văn A", requesterEmail: "a@example.com", requestSummary: "Xin hủy 2 đơn nghỉ phép", templateName: "Báo đã xử lý xong", subject: "", body: "Kính gửi anh/chị:\nIT đã hủy xong 2 đơn nghỉ phép theo yêu cầu.\nRegards," },
              { ticketCode: "900041", ticketId: "100000000000041", requesterName: "Trần Thị B", requesterEmail: "", requestSummary: "Thiếu email người gửi", body: "Kính gửi anh/chị:\nVui lòng bổ sung thông tin.\nRegards,", notes: ["Không có email requester nên ô chọn bị khóa."] },
            ],
          },
        },
      ],
      ilvg_close_ticket: [
        {
          label: "Mẫu A",
          data: {
            tickets: [
              { code: "900001", id: "100000000000001", subject: "Hủy đơn nghỉ phép", requesterName: "Nguyễn A", requesterEmail: "a@example.com", status: "Open", processStatus: "DA_XU_LY", processDetail: "Đã hủy 2 đơn", mailStatus: "DA_GUI", mailDetail: "Đã gửi mail báo xử lý xong" },
              { code: "900002", id: "100000000000002", subject: "Phân quyền QTNS", requesterName: "Lê C", requesterEmail: "c@example.com", status: "Open", processStatus: "CHO_XAC_NHAN", processDetail: "Đã gán quyền, chờ gửi mail", mailStatus: "CHUA_GUI", mailDraft: "Kính gửi anh/chị:\nIT đã xử lý xong yêu cầu của anh/chị. Anh/chị vui lòng kiểm tra lại nhé.\nRegards," },
              { code: "900003", id: "100000000000003", subject: "Lỗi ảnh đại diện", requesterName: "Trần B", requesterEmail: "b@example.com", status: "On Hold", processStatus: "CAN_BAN_XEM", processDetail: "Kiểm tra lỗi ảnh trên giao diện" },
              { code: "900004", id: "100000000000004", subject: "Thiếu mã yêu cầu", requesterName: "Phạm D", requesterEmail: "d@example.com", status: "Open", processStatus: "LOI", processDetail: "Chưa gửi được mail", mailStatus: "LOI", mailDetail: "Ticket không gán cho bạn" },
              { code: "900005", id: "100000000000005", subject: "Mở khóa công", requesterName: "Vũ E", requesterEmail: "e@example.com", status: "Resolved", processStatus: "DA_XU_LY", processDetail: "Đã mở khóa 1 đơn", mailStatus: "KHONG_RO" },
            ],
          },
        },
        {
          label: "Mẫu B (KQ)",
          data: {
            tickets: [
              { code: "900001", subject: "Hủy đơn nghỉ phép", status: "Closed", processStatus: "DA_XU_LY", closeStatus: "DA_DONG", mailStatus: "DA_GUI" },
              { code: "900002", subject: "Phân quyền QTNS", status: "Resolved", processStatus: "DA_XU_LY", closeStatus: "LOI", closeDetail: "Ticket không gán cho bạn", mailStatus: "LOI" },
              { code: "900003", subject: "Lỗi ảnh đại diện", status: "Open", processStatus: "CAN_BAN_XEM", closeStatus: "KHONG_RO", closeDetail: "Hết thời gian chờ", mailStatus: "KHONG_RO" },
            ],
          },
        },
        {
          label: "Giữ chọn",
          data: {
            tickets: [
              { code: "900001", id: "100000000000001", subject: "Hủy đơn nghỉ phép", requesterName: "Nguyễn A", requesterEmail: "a@example.com", status: "Open", processStatus: "DA_XU_LY", processDetail: "Đã hủy 2 đơn", mailStatus: "DA_GUI", mailDetail: "Đã gửi mail báo xử lý xong", selected: true },
              { code: "900002", id: "100000000000002", subject: "Phân quyền QTNS", requesterName: "Lê C", requesterEmail: "c@example.com", status: "Open", processStatus: "DA_XU_LY", processDetail: "Đã gán quyền HR", mailStatus: "CHUA_GUI", selected: false },
            ],
          },
        },
      ],
      ilvg_status_dashboard: [
        {
          label: "5 kết quả",
          data: {
            title: "Kết quả xử lý lô ticket ILVG",
            summary: "2 thành công, 1 đã gửi mail, 1 cần bạn xem, 1 lỗi.",
            results: [
              { ticketCode: "900050", ticketId: "100000000000050", requestId: "7949117.1", action: "Hủy đơn nghỉ phép", status: "DA_HUY", detail: "Đã hủy thành công đơn nghỉ ngày 20/12/2026." },
              { ticketCode: "900051", ticketId: "100000000000051", action: "Phân quyền QTNS", status: "DA_GAN", detail: "Đã gán quyền Quản trị chấm công." },
              { ticketCode: "900052", ticketId: "100000000000052", action: "Gửi mail requester", status: "DA_GUI_MAIL", detail: "Đã gửi mail hướng dẫn bổ sung thông tin.", mailBody: "Kính gửi anh/chị:\nVui lòng cung cấp mã yêu cầu cần hủy.\nRegards," },
              { ticketCode: "900053", ticketId: "100000000000053", action: "Kiểm tra thủ công", status: "CAN_BAN_XEM", detail: "Đơn thuộc loại cần xử lý thủ công.", notes: "Cần kiểm tra trực tiếp trên hệ thống." },
              { ticketCode: "900054", ticketId: "100000000000054", action: "Đóng ticket", status: "LOI", detail: "Ticket không gán cho bạn." },
            ],
          },
        },
      ],
    };

    const frame = document.getElementById("app-frame");
    const logBody = document.getElementById("log-body");
    const argsInput = document.getElementById("args-input");
    const toolSelect = document.getElementById("tool-select");
    const presetBox = document.getElementById("preset-buttons");
    let theme = "light";
    let displayMode = "inline";
    let currentToolResult = null;
    let currentToolArgs = {};
    let activePresetIdx = 0;
    let rpcSeq = 1;

    function addLog(tag, data, cls) {
      const div = document.createElement("div");
      div.className = "log-item " + (cls || "");
      div.textContent = `[${new Date().toLocaleTimeString()}] ${tag}: ` + JSON.stringify(data, null, 0).slice(0, 400);
      logBody.prepend(div);
    }

    function renderPresetButtons() {
      const list = MOCK_PRESETS[toolSelect.value] || [];
      presetBox.innerHTML = "";
      list.forEach((p, idx) => {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.textContent = p.label;
        if (idx === activePresetIdx) btn.className = "preset-active";
        btn.addEventListener("click", () => {
          activePresetIdx = idx;
          argsInput.value = JSON.stringify(p.data, null, 2);
          renderPresetButtons();
          loadTool();
        });
        presetBox.appendChild(btn);
      });
    }

    function setDefaultArgs() {
      activePresetIdx = 0;
      const list = MOCK_PRESETS[toolSelect.value] || [];
      argsInput.value = JSON.stringify(list.length ? list[0].data : {}, null, 2);
      renderPresetButtons();
    }

    async function mcpCall(method, params) {
      const headers = { "Content-Type": "application/json", "Accept": "application/json, text/event-stream" };
      const key = new URLSearchParams(location.search).get("api_key");
      if (key) headers["X-API-Key"] = key;
      const resp = await fetch("/mcp", {
        method: "POST",
        headers,
        body: JSON.stringify({ jsonrpc: "2.0", id: rpcSeq++, method, params }),
      });
      const json = await resp.json();
      if (json.error) throw new Error(json.error.message);
      return json.result;
    }

    function sendToFrame(msg) {
      if (frame.contentWindow) frame.contentWindow.postMessage(msg, "*");
    }

    async function loadTool() {
      const toolName = toolSelect.value;
      try {
        currentToolArgs = JSON.parse(argsInput.value || "{}");
      } catch (err) {
        addLog("JSON ERR", { error: err.message }, "err");
        return;
      }
      try {
        const toolsRes = await mcpCall("tools/list", {});
        const toolDef = (toolsRes.tools || []).find((t) => t.name === toolName);
        const uri = toolDef && toolDef._meta && toolDef._meta.ui && toolDef._meta.ui.resourceUri;
        currentToolResult = await mcpCall("tools/call", { name: toolName, arguments: currentToolArgs });
        const resRead = await mcpCall("resources/read", { uri });
        const item = resRead.contents[0];
        document.getElementById("stage-info").textContent = `${toolName} → ${uri} (${item.mimeType})`;
        addLog("HOST → resources/read", { uri, mimeType: item.mimeType }, "in");
        frame.srcdoc = item.text;
      } catch (err) {
        addLog("MCP ERR", { error: err.message }, "err");
      }
    }

    window.addEventListener("message", async (ev) => {
      if (ev.source !== frame.contentWindow) return;
      const msg = ev.data;
      if (!msg || msg.jsonrpc !== "2.0") return;

      if (msg.method === "ui/initialize") {
        addLog("APP → ui/initialize", msg.params);
        sendToFrame({
          jsonrpc: "2.0",
          id: msg.id,
          result: {
            protocolVersion: "2026-01-26",
            hostInfo: { name: "ilvg-host-test-console", version: "1.0.0" },
            hostCapabilities: {
              openLinks: {},
              serverTools: {},
              serverResources: {},
              message: { text: {} },
              updateModelContext: { text: {}, structuredContent: {} },
            },
            hostContext: {
              theme,
              locale: "vi-VN",
              displayMode,
              availableDisplayModes: ["inline", "fullscreen"],
            },
          },
        });
      } else if (msg.method === "ui/notifications/initialized") {
        addLog("APP → initialized", {}, "in");
        sendToFrame({ jsonrpc: "2.0", method: "ui/notifications/tool-input", params: { arguments: currentToolArgs } });
        sendToFrame({ jsonrpc: "2.0", method: "ui/notifications/tool-result", params: currentToolResult });
      } else if (msg.method === "ui/notifications/size-changed") {
        const h = Math.max(300, Math.min(1800, Number(msg.params && msg.params.height) || 450));
        frame.style.height = h + "px";
      } else if (msg.method === "ui/request-display-mode") {
        displayMode = msg.params.mode === "fullscreen" ? "fullscreen" : "inline";
        document.getElementById("layout").classList.toggle("fullscreen", displayMode === "fullscreen");
        sendToFrame({ jsonrpc: "2.0", id: msg.id, result: { mode: displayMode } });
        addLog("DISPLAY MODE", { mode: displayMode }, "in");
      } else if (msg.method === "ui/message") {
        addLog("APP → ui/message", msg.params, "msg");
        sendToFrame({ jsonrpc: "2.0", id: msg.id, result: {} });
      } else if (msg.method === "ui/update-model-context") {
        addLog("APP → ui/update-model-context", msg.params, "msg");
        sendToFrame({ jsonrpc: "2.0", id: msg.id, result: {} });
      } else if (msg.method === "ui/open-link") {
        addLog("APP → ui/open-link", msg.params, "msg");
        sendToFrame({ jsonrpc: "2.0", id: msg.id, result: {} });
      } else if (msg.method === "tools/call") {
        try {
          const r = await mcpCall("tools/call", msg.params);
          addLog("APP → tools/call", { name: msg.params.name, ok: !r.isError }, "in");
          sendToFrame({ jsonrpc: "2.0", id: msg.id, result: r });
        } catch (err) {
          addLog("tools/call ERR", { error: err.message }, "err");
          sendToFrame({ jsonrpc: "2.0", id: msg.id, error: { code: -32000, message: err.message } });
        }
      } else if (msg.method === "resources/read") {
        try {
          const r = await mcpCall("resources/read", msg.params);
          sendToFrame({ jsonrpc: "2.0", id: msg.id, result: r });
        } catch (err) {
          sendToFrame({ jsonrpc: "2.0", id: msg.id, error: { code: -32002, message: err.message } });
        }
      }
    });

    document.getElementById("btn-load").addEventListener("click", loadTool);
    toolSelect.addEventListener("change", () => { setDefaultArgs(); loadTool(); });
    document.getElementById("btn-theme").addEventListener("click", () => {
      theme = theme === "light" ? "dark" : "light";
      document.body.classList.toggle("dark", theme === "dark");
      document.getElementById("btn-theme").textContent = theme === "light" ? "Dark Mode" : "Light Mode";
      sendToFrame({ jsonrpc: "2.0", method: "ui/notifications/host-context-changed", params: { theme } });
    });
    document.getElementById("btn-clear-log").addEventListener("click", () => { logBody.innerHTML = ""; });

    setDefaultArgs();
    loadTool();
  </script>
</body>
</html>"""
