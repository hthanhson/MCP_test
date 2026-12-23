"""Shared Fluent-inspired styles and MCP Apps postMessage JSON-RPC 2.0 client bridge."""

from html import escape

from mcp_core.config import MCP_APPS_PROTOCOL_VERSION, SDP_REQUEST_URL_TEMPLATE

SHARED_CSS = """
:root {
  --bg: #ffffff;
  --bg-subtle: #f6f8fa;
  --bg-elevated: #ffffff;
  --bg-hover: #f0f3f7;
  --text: #1f2328;
  --text-muted: #59636e;
  --text-subtle: #6e7781;
  --border: #d8dee4;
  --border-strong: #c1c8d0;
  --accent: #0f6cbd;
  --accent-hover: #115ea3;
  --accent-soft: #ebf3fc;
  --accent-text: #ffffff;
  --ok-bg: #e6f4ea;
  --ok-fg: #137333;
  --ok-bd: #b7dfc1;
  --warn-bg: #fff4ce;
  --warn-fg: #8a5300;
  --warn-bd: #f0d07a;
  --err-bg: #fdecec;
  --err-fg: #b42318;
  --err-bd: #f3b8b4;
  --orange-bg: #fff1e6;
  --orange-fg: #b44b00;
  --orange-bd: #f2bf96;
  --info-bg: #ebf3fc;
  --info-fg: #0b5394;
  --info-bd: #b7d4f4;
  --radius-sm: 6px;
  --radius-md: 10px;
  --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.05);
  --font: "Segoe UI", -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif;
  --mono: ui-monospace, SFMono-Regular, Consolas, "Liberation Mono", Menlo, monospace;
}

@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    --bg: #1e1f22;
    --bg-subtle: #26282c;
    --bg-elevated: #2b2d32;
    --bg-hover: #32353b;
    --text: #eef0f3;
    --text-muted: #b0b7c3;
    --text-subtle: #8c95a3;
    --border: #3a3d45;
    --border-strong: #4d515b;
    --accent: #479ef5;
    --accent-hover: #62abf5;
    --accent-soft: rgba(71, 158, 245, 0.16);
    --accent-text: #0f1720;
    --ok-bg: rgba(46, 160, 67, 0.18);
    --ok-fg: #7ee787;
    --ok-bd: rgba(63, 185, 80, 0.4);
    --warn-bg: rgba(210, 153, 34, 0.2);
    --warn-fg: #f2cc60;
    --warn-bd: rgba(210, 153, 34, 0.45);
    --err-bg: rgba(248, 81, 73, 0.18);
    --err-fg: #ffa198;
    --err-bd: rgba(248, 81, 73, 0.42);
    --orange-bg: rgba(219, 109, 40, 0.2);
    --orange-fg: #ffa657;
    --orange-bd: rgba(219, 109, 40, 0.45);
    --info-bg: rgba(71, 158, 245, 0.18);
    --info-fg: #9ccbfa;
    --info-bd: rgba(71, 158, 245, 0.42);
    --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.35);
  }
}

:root[data-theme="dark"] {
  --bg: #1e1f22;
  --bg-subtle: #26282c;
  --bg-elevated: #2b2d32;
  --bg-hover: #32353b;
  --text: #eef0f3;
  --text-muted: #b0b7c3;
  --text-subtle: #8c95a3;
  --border: #3a3d45;
  --border-strong: #4d515b;
  --accent: #479ef5;
  --accent-hover: #62abf5;
  --accent-soft: rgba(71, 158, 245, 0.16);
  --accent-text: #0f1720;
  --ok-bg: rgba(46, 160, 67, 0.18);
  --ok-fg: #7ee787;
  --ok-bd: rgba(63, 185, 80, 0.4);
  --warn-bg: rgba(210, 153, 34, 0.2);
  --warn-fg: #f2cc60;
  --warn-bd: rgba(210, 153, 34, 0.45);
  --err-bg: rgba(248, 81, 73, 0.18);
  --err-fg: #ffa198;
  --err-bd: rgba(248, 81, 73, 0.42);
  --orange-bg: rgba(219, 109, 40, 0.2);
  --orange-fg: #ffa657;
  --orange-bd: rgba(219, 109, 40, 0.45);
  --info-bg: rgba(71, 158, 245, 0.18);
  --info-fg: #9ccbfa;
  --info-bd: rgba(71, 158, 245, 0.42);
  --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.35);
}

* { box-sizing: border-box; }
html, body {
  margin: 0;
  padding: 0;
  font-family: var(--font-sans, var(--font));
  font-size: 13px;
  line-height: 1.45;
  color: var(--color-text-primary, var(--text));
  background: var(--color-background-primary, var(--bg));
}

.app-shell {
  padding: 14px;
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-height: 210px;
}

.header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 10px;
  flex-wrap: wrap;
}
.header-title {
  margin: 0;
  font-size: 15px;
  font-weight: 600;
  letter-spacing: -0.01em;
}
.header-sub {
  margin: 2px 0 0;
  font-size: 12px;
  color: var(--text-muted);
}
.header-actions {
  display: flex;
  align-items: center;
  gap: 6px;
}

.kpi-row {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(112px, 1fr));
  gap: 8px;
}
.kpi {
  background: var(--bg-subtle);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 8px 10px;
}
.kpi-label { font-size: 11px; color: var(--text-muted); }
.kpi-value { font-size: 18px; font-weight: 600; margin-top: 2px; }
.kpi.ok .kpi-value { color: var(--ok-fg); }
.kpi.warn .kpi-value { color: var(--warn-fg); }
.kpi.err .kpi-value { color: var(--err-fg); }
.kpi.info .kpi-value { color: var(--accent); }

.toolbar {
  display: flex;
  gap: 8px;
  align-items: center;
  flex-wrap: wrap;
}
.input, .select, .textarea {
  font-family: inherit;
  font-size: 12.5px;
  color: var(--text);
  background: var(--bg-elevated);
  border: 1px solid var(--border-strong);
  border-radius: var(--radius-sm);
  padding: 6px 9px;
  outline: none;
  transition: border-color 0.12s ease;
}
.input:focus, .select:focus, .textarea:focus {
  border-color: var(--accent);
  box-shadow: 0 0 0 2px var(--accent-soft);
}
.input-search { flex: 1; min-width: 180px; }
.input-sm { padding: 4px 7px; font-size: 12px; }
.textarea { width: 100%; resize: vertical; min-height: 54px; }

.pill-group { display: flex; gap: 5px; flex-wrap: wrap; }
.pill {
  border: 1px solid var(--border);
  background: var(--bg-elevated);
  color: var(--text-muted);
  border-radius: 999px;
  padding: 3px 10px;
  font-size: 11.5px;
  font-weight: 500;
  cursor: pointer;
}
.pill:hover { background: var(--bg-hover); }
.pill.active {
  background: var(--accent-soft);
  color: var(--accent);
  border-color: var(--accent);
}

.badge {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 11px;
  font-weight: 600;
  padding: 2px 7px;
  border-radius: 999px;
  border: 1px solid transparent;
  white-space: nowrap;
}
.badge-ok { background: var(--ok-bg); color: var(--ok-fg); border-color: var(--ok-bd); }
.badge-warn { background: var(--warn-bg); color: var(--warn-fg); border-color: var(--warn-bd); }
.badge-orange { background: var(--orange-bg); color: var(--orange-fg); border-color: var(--orange-bd); }
.badge-err { background: var(--err-bg); color: var(--err-fg); border-color: var(--err-bd); }
.badge-info { background: var(--info-bg); color: var(--info-fg); border-color: var(--info-bd); }
.badge-neutral { background: var(--bg-subtle); color: var(--text-muted); border-color: var(--border); }

.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 5px;
  font-family: inherit;
  font-size: 12.5px;
  font-weight: 600;
  border-radius: var(--radius-sm);
  padding: 6px 12px;
  border: 1px solid var(--border-strong);
  background: var(--bg-elevated);
  color: var(--text);
  cursor: pointer;
  transition: background 0.12s ease, opacity 0.12s ease;
}
.btn:hover:not(:disabled) { background: var(--bg-hover); }
.btn:disabled { opacity: 0.48; cursor: not-allowed; }
.btn-primary {
  background: var(--accent);
  color: var(--accent-text);
  border-color: var(--accent);
}
.btn-primary:hover:not(:disabled) { background: var(--accent-hover); }
.btn-danger {
  background: var(--err-bg);
  color: var(--err-fg);
  border-color: var(--err-bd);
}
.btn-sm { padding: 4px 8px; font-size: 11.5px; font-weight: 500; }
.btn-ghost { border-color: transparent; background: transparent; color: var(--accent); }
.btn-ghost:hover:not(:disabled) { background: var(--accent-soft); }

.link-btn {
  background: none;
  border: none;
  padding: 0;
  font: inherit;
  font-weight: 600;
  color: var(--accent);
  cursor: pointer;
  text-decoration: none;
}
.link-btn:hover { text-decoration: underline; }

.table-wrap {
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  overflow-x: auto;
  background: var(--bg-elevated);
  box-shadow: var(--shadow-sm);
}
table {
  width: 100%;
  border-collapse: collapse;
  font-size: 12.5px;
}
thead th {
  text-align: left;
  font-size: 11.5px;
  font-weight: 600;
  color: var(--text-muted);
  background: var(--bg-subtle);
  border-bottom: 1px solid var(--border);
  padding: 8px 10px;
  white-space: nowrap;
}
tbody td {
  padding: 8px 10px;
  border-bottom: 1px solid var(--border);
  vertical-align: top;
}
tbody tr:last-child td { border-bottom: none; }
tbody tr:hover { background: var(--bg-hover); }
tbody tr.selected { background: var(--accent-soft); }

.card {
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  background: var(--bg-elevated);
  padding: 12px;
  box-shadow: var(--shadow-sm);
}
.card + .card { margin-top: 8px; }
.card-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  flex-wrap: wrap;
  margin-bottom: 8px;
}

.banner {
  padding: 8px 11px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border);
  font-size: 12px;
  display: flex;
  flex-direction: column;
  gap: 3px;
}
.banner-warn { background: var(--warn-bg); color: var(--warn-fg); border-color: var(--warn-bd); }
.banner-err { background: var(--err-bg); color: var(--err-fg); border-color: var(--err-bd); }
.banner-ok { background: var(--ok-bg); color: var(--ok-fg); border-color: var(--ok-bd); }
.banner-info { background: var(--info-bg); color: var(--info-fg); border-color: var(--info-bd); }

.footer-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  flex-wrap: wrap;
  padding-top: 8px;
  border-top: 1px solid var(--border);
}
.footer-meta { font-size: 11px; color: var(--text-subtle); }
.btn-row { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }

.grid-2 { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 10px; }
.grid-3 { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 8px; }
.field { display: flex; flex-direction: column; gap: 3px; }
.field label { font-size: 11.5px; font-weight: 600; color: var(--text-muted); }

.meter {
  height: 6px;
  border-radius: 999px;
  background: var(--border);
  overflow: hidden;
  min-width: 72px;
}
.meter > span {
  display: block;
  height: 100%;
  border-radius: 999px;
  background: var(--ok-fg);
}
.meter.warn > span { background: var(--warn-fg); }
.meter.err > span { background: var(--err-fg); }

.muted { color: var(--text-muted); }
.mono { font-family: var(--mono); font-size: 11.5px; }
.empty {
  text-align: center;
  color: var(--text-muted);
  padding: 24px 12px;
  border: 1px dashed var(--border-strong);
  border-radius: var(--radius-md);
}
.toast {
  position: sticky;
  bottom: 0;
  padding: 8px 12px;
  border-radius: var(--radius-sm);
  background: var(--ok-bg);
  color: var(--ok-fg);
  border: 1px solid var(--ok-bd);
  font-weight: 500;
  font-size: 12px;
  display: none;
}
.toast.show { display: block; }
.toast.err { background: var(--err-bg); color: var(--err-fg); border-color: var(--err-bd); }

.err-wrap {
  position: relative;
  display: inline-flex;
  align-items: center;
}
.err-icon-btn {
  position: relative;
  width: 28px;
  height: 28px;
  border-radius: 999px;
  border: 1px solid var(--border);
  background: var(--bg-subtle);
  color: var(--ok-fg);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  padding: 0;
  transition: background 0.12s ease, border-color 0.12s ease;
}
.err-icon-btn svg { width: 15px; height: 15px; display: block; }
.err-icon-btn.has-error {
  background: var(--err-bg);
  border-color: var(--err-bd);
  color: var(--err-fg);
}
.err-icon-btn:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}
.err-count {
  position: absolute;
  top: -5px;
  right: -5px;
  min-width: 15px;
  height: 15px;
  padding: 0 4px;
  border-radius: 999px;
  background: var(--err-fg);
  color: #ffffff;
  font-size: 9.5px;
  font-weight: 700;
  line-height: 15px;
  text-align: center;
  display: none;
}
.err-icon-btn.has-error .err-count { display: inline-block; }
.err-tooltip {
  position: absolute;
  top: calc(100% + 7px);
  right: 0;
  width: min(330px, 78vw);
  padding: 9px 11px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border-strong);
  background: var(--bg-elevated);
  color: var(--text);
  box-shadow: 0 8px 20px rgba(0, 0, 0, 0.18);
  font-size: 12px;
  line-height: 1.45;
  z-index: 50;
  opacity: 0;
  visibility: hidden;
  transform: translateY(-3px);
  transition: opacity 0.14s ease, transform 0.14s ease, visibility 0.14s ease;
  pointer-events: none;
  text-align: left;
  white-space: normal;
  word-break: break-word;
}
.err-tooltip.has-error {
  border-color: var(--err-bd);
  background: var(--err-bg);
  color: var(--err-fg);
}
.err-tooltip-title {
  font-weight: 700;
  margin-bottom: 3px;
  font-size: 12px;
}
.err-tooltip-item + .err-tooltip-item { margin-top: 3px; }
.err-wrap:hover .err-tooltip,
.err-wrap:focus-within .err-tooltip {
  opacity: 1;
  visibility: visible;
  transform: translateY(0);
  pointer-events: auto;
}
"""

SHARED_JS = f"""
(function () {{
  const PROTOCOL_VERSION = "{MCP_APPS_PROTOCOL_VERSION}";
  const DEFAULT_SDP_URL = "{SDP_REQUEST_URL_TEMPLATE}";

  let nextId = 1;
  const pending = new Map();
  let hostContext = {{ theme: "light", displayMode: "inline", availableDisplayModes: ["inline", "fullscreen"] }};
  let initialized = false;
  let sizeTimer = null;
  let lastW = 0;
  let lastH = 0;
  let callbacks = {{}};

  function esc(val) {{
    if (val === null || val === undefined) return "";
    return String(val)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }}

  function safeHttpUrl(url) {{
    try {{
      const u = new URL(String(url));
      if (u.protocol === "https:" || u.protocol === "http:") return u.toString();
    }} catch (_e) {{}}
    return "";
  }}

  function sdpTicketUrl(ticketId, template) {{
    const id = String(ticketId || "").trim();
    if (!id) return "";
    const tpl = template || DEFAULT_SDP_URL;
    return safeHttpUrl(tpl.replace("{{id}}", encodeURIComponent(id)));
  }}

  function post(msg) {{
    if (window.parent && window.parent !== window) {{
      window.parent.postMessage(msg, "*");
    }}
  }}

  function request(method, params) {{
    return new Promise((resolve, reject) => {{
      const id = nextId++;
      const timer = setTimeout(() => {{
        if (pending.has(id)) {{
          pending.delete(id);
          reject(new Error("Host timeout for " + method));
        }}
      }}, 20000);
      pending.set(id, {{ resolve, reject, timer }});
      post({{ jsonrpc: "2.0", id, method, params: params || {{}} }});
    }});
  }}

  function notify(method, params) {{
    post({{ jsonrpc: "2.0", method, params: params || {{}} }});
  }}

  function applyHostContext(ctx) {{
    if (!ctx || typeof ctx !== "object") return;
    hostContext = Object.assign({{}}, hostContext, ctx);
    if (ctx.theme === "dark" || ctx.theme === "light") {{
      document.documentElement.setAttribute("data-theme", ctx.theme);
    }}
    if (ctx.styles && ctx.styles.variables && typeof ctx.styles.variables === "object") {{
      const root = document.documentElement;
      Object.entries(ctx.styles.variables).forEach(([k, v]) => {{
        if (k.startsWith("--") && typeof v === "string") {{
          root.style.setProperty(k, v);
        }}
      }});
    }}
    const dmBtn = document.getElementById("btn-display-mode");
    if (dmBtn) {{
      const isFull = hostContext.displayMode === "fullscreen";
      dmBtn.textContent = isFull ? "Thu gọn" : "Toàn màn hình";
      dmBtn.title = isFull ? "Chuyển về chế độ inline" : "Mở rộng toàn màn hình ở side pane";
    }}
    if (typeof callbacks.onContextChange === "function") {{
      callbacks.onContextChange(hostContext);
    }}
  }}

  function notifySize(force) {{
    const el = document.documentElement;
    const body = document.body;
    const w = Math.ceil(Math.max(el.scrollWidth || 0, body ? body.scrollWidth : 0));
    const h = Math.ceil(Math.max(body ? body.getBoundingClientRect().height : 0, body ? body.scrollHeight : 0)) + 2;
    if (!force && Math.abs(w - lastW) < 2 && Math.abs(h - lastH) < 2) return;
    lastW = w;
    lastH = h;
    notify("ui/notifications/size-changed", {{ width: w, height: h }});
  }}

  function scheduleSize() {{
    if (sizeTimer) clearTimeout(sizeTimer);
    sizeTimer = setTimeout(() => notifySize(false), 60);
  }}

  function showToast(text, isError) {{
    const t = document.getElementById("ilvg-toast");
    if (!t) return;
    t.textContent = text;
    t.className = "toast show" + (isError ? " err" : "");
    clearTimeout(showToast._timer);
    showToast._timer = setTimeout(() => {{ t.className = "toast"; }}, 4200);
    scheduleSize();
  }}

  function parseToolResult(params) {{
    if (!params || typeof params !== "object") return null;
    if (params.structuredContent && typeof params.structuredContent === "object") {{
      return params.structuredContent;
    }}
    if (Array.isArray(params.content)) {{
      for (const block of params.content) {{
        if (block && block.type === "text" && typeof block.text === "string") {{
          try {{
            const parsed = JSON.parse(block.text);
            if (parsed && typeof parsed === "object") return parsed;
          }} catch (_e) {{}}
        }}
      }}
    }}
    return null;
  }}

  function onMessage(event) {{
    const msg = event.data;
    if (!msg || typeof msg !== "object" || msg.jsonrpc !== "2.0") return;

    // Response to our request
    if (Object.prototype.hasOwnProperty.call(msg, "id") && !msg.method) {{
      const entry = pending.get(msg.id);
      if (entry) {{
        pending.delete(msg.id);
        clearTimeout(entry.timer);
        if (msg.error) entry.reject(new Error(msg.error.message || "RPC error"));
        else entry.resolve(msg.result);
      }}
      return;
    }}

    // Host -> App request requiring reply
    if (msg.method === "ui/resource-teardown") {{
      post({{ jsonrpc: "2.0", id: msg.id, result: {{}} }});
      return;
    }}

    // Host -> App notifications
    if (msg.method === "ui/notifications/host-context-changed") {{
      applyHostContext(msg.params);
      return;
    }}
    if (msg.method === "ui/notifications/tool-input") {{
      if (typeof callbacks.onToolInput === "function") {{
        callbacks.onToolInput((msg.params && msg.params.arguments) || {{}});
      }}
      scheduleSize();
      return;
    }}
    if (msg.method === "ui/notifications/tool-result") {{
      const data = parseToolResult(msg.params);
      if (typeof callbacks.onToolResult === "function") {{
        callbacks.onToolResult(data, msg.params);
      }}
      scheduleSize();
      return;
    }}
  }}

  async function init(opts) {{
    callbacks = opts || {{}};
    window.addEventListener("message", onMessage);

    if (typeof ResizeObserver !== "undefined" && document.body) {{
      new ResizeObserver(scheduleSize).observe(document.body);
    }}

    try {{
      const res = await request("ui/initialize", {{
        appInfo: {{ name: callbacks.appName || "ilvg-mcp-app", version: "1.0.0" }},
        appCapabilities: {{ availableDisplayModes: ["inline", "fullscreen"] }},
        protocolVersion: PROTOCOL_VERSION,
      }});
      initialized = true;
      if (res && res.hostContext) applyHostContext(res.hostContext);
      notify("ui/notifications/initialized", {{}});
    }} catch (_err) {{
      // Host unavailable (e.g. opened standalone in browser)
      initialized = false;
    }}
    scheduleSize();
  }}

  async function callTool(name, args) {{
    const res = await request("tools/call", {{ name, arguments: args || {{}} }});
    return parseToolResult(res) || res;
  }}

  async function readResource(uri) {{
    return request("resources/read", {{ uri }});
  }}

  async function sendMessage(text) {{
    const payload = {{
      role: "user",
      content: [{{ type: "text", text: String(text) }}],
    }};
    try {{
      const res = await request("ui/message", payload);
      if (res && res.isError) {{
        showToast("Host từ chối gửi tin nhắn.", true);
        return false;
      }}
      showToast("Đã gửi yêu cầu vào cuộc trò chuyện.");
      return true;
    }} catch (err) {{
      showToast("Không gửi được tin nhắn: " + err.message, true);
      return false;
    }}
  }}

  async function updateModelContext(text, structuredContent) {{
    const params = {{}};
    if (text) params.content = [{{ type: "text", text: String(text) }}];
    if (structuredContent && typeof structuredContent === "object") {{
      params.structuredContent = structuredContent;
    }}
    try {{
      await request("ui/update-model-context", params);
      return true;
    }} catch (_e) {{
      return false;
    }}
  }}

  async function openLink(url) {{
    const safe = safeHttpUrl(url);
    if (!safe) {{
      showToast("Liên kết không hợp lệ (chỉ hỗ trợ HTTP/HTTPS).", true);
      return false;
    }}
    try {{
      const res = await request("ui/open-link", {{ url: safe }});
      if (res && res.isError) {{
        showToast("Host không cho phép mở liên kết ngoài.", true);
        return false;
      }}
      return true;
    }} catch (_e) {{
      showToast("Không mở được liên kết qua host.", true);
      return false;
    }}
  }}

  async function toggleDisplayMode() {{
    const target = hostContext.displayMode === "fullscreen" ? "inline" : "fullscreen";
    try {{
      const res = await request("ui/request-display-mode", {{ mode: target }});
      applyHostContext({{ displayMode: (res && res.mode) || target }});
    }} catch (_e) {{
      showToast("Host hiện chưa hỗ trợ đổi chế độ hiển thị.", true);
    }}
  }}

  function setErrors(list) {{
    const btn = document.getElementById("ilvg-err-btn");
    const tip = document.getElementById("ilvg-err-tip");
    const cnt = document.getElementById("ilvg-err-count");
    const icon = document.getElementById("ilvg-err-svg");
    if (!btn || !tip || !cnt || !icon) return;
    const errs = (Array.isArray(list) ? list : [list])
      .map((e) => String(e || "").trim())
      .filter(Boolean);
    if (!errs.length) {{
      btn.className = "err-icon-btn";
      btn.setAttribute("aria-label", "Không có lỗi");
      cnt.textContent = "";
      icon.innerHTML = `<path d="M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20Z" fill="none" stroke="currentColor" stroke-width="2"/><path d="m8.5 12.5 2.5 2.5 4.5-5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>`;
      tip.className = "err-tooltip";
      tip.innerHTML = `<div class="err-tooltip-title">Trạng thái: Bình thường</div><div>Không ghi nhận lỗi hệ thống.</div>`;
    }} else {{
      btn.className = "err-icon-btn has-error";
      btn.setAttribute("aria-label", `Có ${{errs.length}} lỗi — rê chuột để xem chi tiết`);
      cnt.textContent = String(errs.length);
      icon.innerHTML = `<path d="M10.29 3.86 1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0Z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/><path d="M12 9v4M12 17h.01" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>`;
      tip.className = "err-tooltip has-error";
      tip.innerHTML =
        `<div class="err-tooltip-title">Phát hiện ${{errs.length}} lỗi:</div>` +
        errs.map((e) => `<div class="err-tooltip-item">• ${{esc(e)}}</div>`).join("");
    }}
  }}

  window.ILVGMcpApp = {{
    init,
    esc,
    safeHttpUrl,
    sdpTicketUrl,
    callTool,
    readResource,
    sendMessage,
    updateModelContext,
    openLink,
    toggleDisplayMode,
    notifySize: () => notifySize(true),
    showToast,
    setErrors,
    getHostContext: () => hostContext,
    isInitialized: () => initialized,
  }};
}})();
"""


ERROR_ICON_HTML = (
    '<span class="err-wrap" id="ilvg-err-wrap">'
    '<button type="button" class="err-icon-btn" id="ilvg-err-btn" aria-label="Không có lỗi" aria-describedby="ilvg-err-tip">'
    '<svg id="ilvg-err-svg" viewBox="0 0 24 24" aria-hidden="true">'
    '<path d="M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20Z" fill="none" stroke="currentColor" stroke-width="2"/>'
    '<path d="m8.5 12.5 2.5 2.5 4.5-5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'
    '</svg>'
    '<span class="err-count" id="ilvg-err-count"></span>'
    '</button>'
    '<span class="err-tooltip" id="ilvg-err-tip" role="tooltip">'
    '<div class="err-tooltip-title">Trạng thái: Bình thường</div>'
    '<div>Không ghi nhận lỗi hệ thống.</div>'
    '</span>'
    '</span>'
)


def build_mcp_app_html(title: str, body_html: str, app_css: str, app_js: str) -> str:
    """Wrap body, styles, and script into a valid standalone MCP App HTML document."""
    safe_title = escape(title)
    if "<!--err-icon-->" in body_html:
        body_html = body_html.replace("<!--err-icon-->", ERROR_ICON_HTML, 1)
    elif 'id="btn-display-mode"' in body_html:
        body_html = body_html.replace(
            '<button type="button" class="btn btn-sm" id="btn-display-mode"',
            ERROR_ICON_HTML + '\n    <button type="button" class="btn btn-sm" id="btn-display-mode"',
            1,
        )
    return f"""<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{safe_title}</title>
  <style>{SHARED_CSS}
{app_css}</style>
</head>
<body>
  <div class="app-shell">
    {body_html}
    <div id="ilvg-toast" class="toast" role="status" aria-live="polite"></div>
  </div>
  <script>{SHARED_JS}</script>
  <script>{app_js}</script>
</body>
</html>"""
