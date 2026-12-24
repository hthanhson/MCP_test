"""Built-in Copilot Studio Host Test Console at GET /preview (no mock data)."""


def render_preview_host() -> str:
    return """<!DOCTYPE html>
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
    select, button, textarea {
      font: inherit; font-size: 12.5px; padding: 6px 10px; border-radius: 6px;
      border: 1px solid #c1c8d0; background: #fff; color: #1f2328;
    }
    button { cursor: pointer; }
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
      width: 100%; height: 110px; resize: vertical;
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
      <button type="button" id="btn-sample-a" style="display:none">Mẫu A</button>
      <button type="button" id="btn-sample-b" style="display:none">Mẫu B</button>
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
      <div class="stage-head"><strong>Arguments JSON (dữ liệu thật)</strong></div>
      <div class="args-box">
        <textarea id="args-input" spellcheck="false"></textarea>
      </div>
      <div class="stage-head"><strong>Protocol Log (JSON-RPC postMessage)</strong></div>
      <div class="log-body" id="log-body"></div>
    </div>
  </div>

  <script>
    const EMPTY_SCHEMAS = {
      ilvg_ticket_queue: { title: "Danh sách ticket ILVG đang mở", tickets: [] },
      ilvg_permission_preview: { tickets: [] },
      ilvg_request_action_preview: { mode: "cap_nhat_yeu_cau", requests: [] },
      ilvg_review_builder: { mode: "create_form" },
      ilvg_mail_preview: { title: "Mail chờ gửi cho requester", mails: [] },
      ilvg_close_ticket: {
        tickets: [
          { code: "900001", id: "100000000000001", subject: "Hủy đơn nghỉ phép", requesterName: "Nguyễn A", requesterEmail: "a@example.com", status: "Open", processStatus: "DA_XU_LY", processDetail: "Đã hủy 2 đơn", resolution: "Đã hủy 2 đơn nghỉ phép", mailStatus: "DA_GUI", mailDetail: "Đã gửi mail báo xử lý xong" },
          { code: "900002", id: "100000000000002", subject: "Phân quyền QTNS", requesterName: "Lê C", requesterEmail: "c@example.com", status: "Open", processStatus: "CHO_XAC_NHAN", processDetail: "Đã gán quyền, chờ gửi mail", currentResolution: "Đã gán quyền HR cho 1 nhân viên", mailStatus: "CHUA_GUI", mailDraft: "Kính gửi anh/chị:\\nIT đã xử lý xong yêu cầu của anh/chị. Anh/chị vui lòng kiểm tra lại nhé.\\nRegards," },
          { code: "900003", id: "100000000000003", subject: "Lỗi ảnh đại diện", requesterName: "Trần B", requesterEmail: "b@example.com", status: "On Hold", processStatus: "CAN_BAN_XEM", processDetail: "Kiểm tra lỗi ảnh trên giao diện" },
          { code: "900004", id: "100000000000004", subject: "Thiếu mã yêu cầu", requesterName: "Phạm D", requesterEmail: "d@example.com", status: "Open", processStatus: "LOI", processDetail: "Chưa gửi được mail", mailStatus: "LOI", mailDetail: "Ticket không gán cho bạn" },
          { code: "900005", id: "100000000000005", subject: "Mở khóa công", requesterName: "Vũ E", requesterEmail: "e@example.com", status: "Resolved", processStatus: "DA_XU_LY", processDetail: "Đã mở khóa 1 đơn", resolution: "Đã mở khóa công cho 1 đơn", mailStatus: "KHONG_RO" },
        ],
      },
      ilvg_status_dashboard: { title: "Kết quả xử lý ILVG", results: [] },
    };
    const CLOSE_SAMPLE_B = {
      tickets: [
        { code: "900001", subject: "Hủy đơn nghỉ phép", status: "Closed", processStatus: "DA_XU_LY", closeStatus: "DA_DONG" },
        { code: "900002", subject: "Phân quyền QTNS", status: "Resolved", processStatus: "DA_XU_LY", closeStatus: "LOI", closeDetail: "Ticket không gán cho bạn" },
        { code: "900003", subject: "Lỗi ảnh đại diện", status: "Open", processStatus: "CAN_BAN_XEM", closeStatus: "KHONG_RO", closeDetail: "Hết thời gian chờ" },
      ],
    };

    const frame = document.getElementById("app-frame");
    const logBody = document.getElementById("log-body");
    const argsInput = document.getElementById("args-input");
    const toolSelect = document.getElementById("tool-select");
    let theme = "light";
    let displayMode = "inline";
    let currentToolResult = null;
    let currentToolArgs = {};
    let rpcSeq = 1;

    function addLog(tag, data, cls) {
      const div = document.createElement("div");
      div.className = "log-item " + (cls || "");
      div.textContent = `[${new Date().toLocaleTimeString()}] ${tag}: ` + JSON.stringify(data, null, 0).slice(0, 400);
      logBody.prepend(div);
    }

    function setDefaultArgs() {
      argsInput.value = JSON.stringify(EMPTY_SCHEMAS[toolSelect.value] || {}, null, 2);
      const isClose = toolSelect.value === "ilvg_close_ticket";
      document.getElementById("btn-sample-a").style.display = isClose ? "inline-block" : "none";
      document.getElementById("btn-sample-b").style.display = isClose ? "inline-block" : "none";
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
    document.getElementById("btn-sample-a").addEventListener("click", () => {
      argsInput.value = JSON.stringify(EMPTY_SCHEMAS.ilvg_close_ticket, null, 2);
      loadTool();
    });
    document.getElementById("btn-sample-b").addEventListener("click", () => {
      argsInput.value = JSON.stringify(CLOSE_SAMPLE_B, null, 2);
      loadTool();
    });

    setDefaultArgs();
    loadTool();
  </script>
</body>
</html>"""
