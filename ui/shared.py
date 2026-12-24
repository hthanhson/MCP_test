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

.act-group {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  white-space: nowrap;
}
.icon-btn {
  position: relative;
  min-width: 32px;
  min-height: 32px;
  width: 32px;
  height: 32px;
  padding: 0;
  border-radius: var(--radius-sm);
  border: 1px solid transparent;
  background: transparent;
  color: var(--text-muted);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: background 0.12s ease, color 0.12s ease, border-color 0.12s ease;
}
.icon-btn svg { width: 18px; height: 18px; display: block; }
.icon-btn:hover:not(:disabled) {
  background: var(--bg-hover);
  color: var(--accent);
  border-color: var(--border);
}
.icon-btn:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 1px;
  color: var(--accent);
}
.icon-btn:disabled { opacity: 0.4; cursor: not-allowed; }
.icon-btn.hdr-icon {
  min-width: 28px;
  min-height: 28px;
  width: 28px;
  height: 28px;
  border-color: var(--border-strong);
  background: var(--bg-elevated);
  color: var(--text);
}
.icon-btn.hdr-icon svg { width: 15px; height: 15px; }
.icon-btn.hdr-icon:hover:not(:disabled) {
  background: var(--bg-hover);
  color: var(--accent);
}
.icon-btn[data-tip]::after {
  content: attr(data-tip);
  position: absolute;
  bottom: calc(100% + 6px);
  right: 0;
  padding: 4px 8px;
  border-radius: 5px;
  background: var(--text);
  color: var(--bg);
  font-size: 11px;
  font-weight: 500;
  line-height: 1.25;
  white-space: nowrap;
  opacity: 0;
  visibility: hidden;
  pointer-events: none;
  z-index: 60;
  box-shadow: 0 3px 10px rgba(0, 0, 0, 0.22);
}
.icon-btn[data-tip]:hover::after,
.icon-btn[data-tip]:focus-visible::after {
  opacity: 1;
  visibility: visible;
}
.icon-btn.hdr-icon[data-tip]::after {
  bottom: auto;
  top: calc(100% + 6px);
}
.act-spacer {
  display: inline-block;
  width: 32px;
  height: 32px;
  flex-shrink: 0;
}

.ilvg-popover {
  position: absolute;
  z-index: 900;
  width: min(420px, calc(100vw - 16px));
  max-width: 420px;
  background: var(--bg-elevated);
  color: var(--text);
  border: 1px solid var(--border-strong);
  border-radius: var(--radius-md);
  box-shadow: 0 10px 28px rgba(0, 0, 0, 0.24);
  padding: 12px;
  display: flex;
  flex-direction: column;
  gap: 9px;
}
.pop-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}
.pop-title {
  margin: 0;
  font-size: 14px;
  font-weight: 600;
}
.pop-sub {
  font-size: 12px;
  color: var(--text-muted);
}
.pop-foot {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 8px;
  padding-top: 6px;
  border-top: 1px solid var(--border);
}

.qm-to {
  font-size: 12.5px;
  color: var(--text);
  padding: 6px 8px;
  border-radius: var(--radius-sm);
  background: var(--bg-subtle);
  border: 1px solid var(--border);
}
.qm-note {
  font-size: 11.5px;
  color: var(--warn-fg);
  margin-top: 3px;
}
.qm-err {
  font-size: 11.5px;
  color: var(--err-fg);
  font-weight: 600;
  margin-top: 3px;
}
.input.input-err {
  border-color: var(--err-fg);
  box-shadow: 0 0 0 2px var(--err-bg);
}
.qm-body {
  min-height: 152px;
  line-height: 1.5;
  white-space: pre-wrap;
}
.qm-screen-head-left {
  display: flex;
  align-items: center;
  gap: 6px;
}

.pager {
  display: inline-flex;
  align-items: stretch;
  flex-wrap: nowrap;
}
.pg-btn, .pg-ellipsis {
  min-width: 34px;
  height: 34px;
  padding: 0 9px;
  margin-left: -1px;
  border: 1px solid var(--border);
  background: var(--bg-elevated);
  color: var(--text);
  font-family: inherit;
  font-size: 13px;
  font-weight: 500;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  line-height: 1;
}
.pg-btn:first-child, .pg-ellipsis:first-child {
  margin-left: 0;
  border-top-left-radius: 3px;
  border-bottom-left-radius: 3px;
}
.pg-btn:last-child, .pg-ellipsis:last-child {
  border-top-right-radius: 3px;
  border-bottom-right-radius: 3px;
}
.pg-btn { cursor: pointer; transition: background 0.12s ease; }
.pg-btn:hover:not(:disabled):not(.active) { background: var(--bg-hover); }
.pg-btn.active {
  position: relative;
  z-index: 1;
  background: #2fa4f5;
  border-color: #2fa4f5;
  color: #ffffff;
  font-weight: 700;
}
:root[data-theme="dark"] .pg-btn.active {
  background: #2b8fe0;
  border-color: #2b8fe0;
  color: #ffffff;
}
.pg-btn svg { width: 15px; height: 15px; display: block; }
.pg-ellipsis { color: var(--text-muted); cursor: default; user-select: none; }
"""

SHARED_JS = (
    r"""
(function () {
  const PROTOCOL_VERSION = "__PROTOCOL_VERSION__";
  const DEFAULT_SDP_URL = "__DEFAULT_SDP_URL__";
  const DEFAULT_MAIL_BODY = "Kính gửi anh/chị:\n\nRegards,";
  const EMAIL_RE = /^[^\s@,;<>]+@[^\s@,;<>]+\.[^\s@,;<>]{2,}$/;

  const ICONS = {
    playCircle: '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M10 8.5v7l5.5-3.5Z" fill="currentColor"/></svg>',
    retryArrow: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12a8 8 0 1 0 2.34-5.66L4 8.7" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/><path d="M4 4v4.7h4.7" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    envelope: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="m3.5 7 8.5 6 8.5-6" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    checkCircle: '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="m8.2 12.2 2.6 2.6 5-5.2" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    backArrow: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 6 9 12l6 6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    closeX: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>',
    editPencil: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20h9" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></svg>',
    mailUnsent: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2.5" y="5" width="17" height="13" rx="2" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="m3 7 8 5.6L19 7" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    mailSent: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2" y="4.5" width="17" height="13" rx="2" fill="none" stroke="currentColor" stroke-width="1.75"/><path d="m2.5 6.5 8 5.5 8-5.5" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"/><circle cx="18.2" cy="16.4" r="5" fill="var(--bg-elevated)" stroke="currentColor" stroke-width="1.7"/><path d="m15.7 16.5 1.7 1.7 3.3-3.4" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    mailError: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2" y="4.5" width="17" height="13" rx="2" fill="none" stroke="currentColor" stroke-width="1.75"/><path d="m2.5 6.5 8 5.5 8-5.5" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"/><circle cx="18.2" cy="16.4" r="5" fill="var(--bg-elevated)" stroke="currentColor" stroke-width="1.7"/><path d="M18.2 13.8v3" fill="none" stroke="currentColor" stroke-width="1.95" stroke-linecap="round"/><circle cx="18.2" cy="18.9" r="0.95" fill="currentColor"/></svg>',
    mailUnknown: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2" y="4.5" width="17" height="13" rx="2" fill="none" stroke="currentColor" stroke-width="1.75"/><path d="m2.5 6.5 8 5.5 8-5.5" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"/><circle cx="18.2" cy="16.4" r="5" fill="var(--bg-elevated)" stroke="currentColor" stroke-width="1.7"/><path d="M16.7 14.9a1.6 1.6 0 0 1 3.1.4c0 1-1.5 1.2-1.5 2.1" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round"/><circle cx="18.2" cy="19.1" r="0.9" fill="currentColor"/></svg>',
  };

  let nextId = 1;
  const pending = new Map();
  let hostContext = { theme: "light", displayMode: "inline", availableDisplayModes: ["inline", "fullscreen"] };
  let initialized = false;
  let sizeTimer = null;
  let lastW = 0;
  let lastH = 0;
  let callbacks = {};
  let savedBodyMinHeight = null;

  function esc(val) {
    if (val === null || val === undefined) return "";
    return String(val)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function normTicketCode(raw) {
    return String(raw || "").trim().replace(/^#+/, "");
  }

  function sanitizeDelims(text) {
    return String(text || "").replace(/<<</g, "«").replace(/>>>/g, "»");
  }

  function parseCc(raw) {
    const tokens = String(raw || "")
      .split(/[,;\s]+/)
      .map((s) => s.trim())
      .filter(Boolean);
    const seen = new Set();
    const list = [];
    const invalid = [];
    tokens.forEach((tok) => {
      const key = tok.toLowerCase();
      if (!EMAIL_RE.test(tok)) {
        if (!seen.has("inv:" + key)) {
          seen.add("inv:" + key);
          invalid.push(tok);
        }
        return;
      }
      if (!seen.has(key)) {
        seen.add(key);
        list.push(tok);
      }
    });
    return { list, invalid, normalized: list.join(", ") };
  }

  function isDefaultBody(body) {
    return String(body || "").replace(/\r\n/g, "\n").trim() === DEFAULT_MAIL_BODY.trim();
  }

  function canSendQuickMailDraft(draft) {
    if (!draft || draft.sent || draft.sending) return false;
    const body = String(draft.body || "");
    if (!body.trim()) return false;
    if (!draft.allowDefaultBody && isDefaultBody(body)) return false;
    const cc = parseCc(draft.ccRaw || "");
    if (cc.invalid.length > 0) return false;
    return true;
  }

  function formatRecipientLabel(target) {
    const name = String((target && target.requesterName) || "").trim();
    const email = String((target && target.requesterEmail) || "").trim();
    if (email && name) return `${name} (${email})`;
    if (email) return email;
    return "Requester của ticket (email lấy từ ticket khi gửi)";
  }

  function renderMailFormHtml(prefix, target, draft, opts) {
    const dis = draft && (draft.sent || draft.sending) ? "disabled" : "";
    const ccInfo = parseCc((draft && draft.ccRaw) || "");
    const recipient = formatRecipientLabel(target);
    const showSentBanner = Boolean(draft && draft.sent);
    const noticeHtml = (opts && opts.noticeHtml) || "";
    const ccErrText = ccInfo.invalid.length ? `Email không hợp lệ: ${ccInfo.invalid.join(", ")}` : "";
    return `
      ${showSentBanner ? `<div class="banner banner-ok">Đã chuyển cho agent.</div>` : ""}
      ${noticeHtml}
      <div class="field">
        <label>Tới</label>
        <div class="qm-to">${esc(recipient)}</div>
      </div>
      <div class="field">
        <label for="${prefix}-cc">CC (không bắt buộc)</label>
        <input type="text" id="${prefix}-cc" class="input ${ccErrText ? "input-err" : ""}" value="${esc((draft && draft.ccRaw) || "")}" placeholder="b@example.com, c@example.com" ${dis} />
        <div class="qm-err" id="${prefix}-cc-err" style="display:${ccErrText ? "block" : "none"}">${esc(ccErrText)}</div>
        <div class="qm-note" id="${prefix}-cc-note" style="display:${ccInfo.list.length ? "block" : "none"}">Mail có CC gửi từ hộp thư chung qua Outlook. Thư trả lời về hộp thư đó, không về ticket.</div>
      </div>
      <div class="field">
        <label for="${prefix}-subject">Tiêu đề (không bắt buộc)</label>
        <input type="text" id="${prefix}-subject" class="input" value="${esc((draft && draft.subject) || "")}" placeholder='Để trống: tự đặt "Re: ..."' ${dis} />
      </div>
      <div class="field">
        <label for="${prefix}-body">Nội dung</label>
        <textarea id="${prefix}-body" class="textarea qm-body" rows="8" ${dis}>${esc(draft && draft.body !== undefined ? draft.body : DEFAULT_MAIL_BODY)}</textarea>
      </div>
    `;
  }

  function bindMailForm(prefix, draft, sendBtnEl, onChange) {
    const ccEl = document.getElementById(prefix + "-cc");
    const ccErrEl = document.getElementById(prefix + "-cc-err");
    const ccNoteEl = document.getElementById(prefix + "-cc-note");
    const subjEl = document.getElementById(prefix + "-subject");
    const bodyEl = document.getElementById(prefix + "-body");

    function syncValidation(heightChanged) {
      const cc = parseCc(draft.ccRaw || "");
      const hasErr = cc.invalid.length > 0;
      const errWasVisible = ccErrEl ? ccErrEl.style.display !== "none" : false;
      const noteWasVisible = ccNoteEl ? ccNoteEl.style.display !== "none" : false;
      if (ccEl) ccEl.classList.toggle("input-err", hasErr);
      if (ccErrEl) {
        ccErrEl.textContent = hasErr ? `Email không hợp lệ: ${cc.invalid.join(", ")}` : "";
        ccErrEl.style.display = hasErr ? "block" : "none";
      }
      if (ccNoteEl) {
        ccNoteEl.style.display = cc.list.length > 0 ? "block" : "none";
      }
      if (sendBtnEl) {
        sendBtnEl.disabled = !canSendQuickMailDraft(draft);
      }
      const layoutChanged = Boolean(heightChanged) || errWasVisible !== hasErr || noteWasVisible !== (cc.list.length > 0);
      if (layoutChanged && typeof onChange === "function") onChange();
    }

    if (ccEl) {
      ccEl.addEventListener("input", () => {
        draft.ccRaw = ccEl.value;
        syncValidation();
      });
      ccEl.addEventListener("blur", () => {
        const cc = parseCc(ccEl.value);
        if (cc.invalid.length === 0 && ccEl.value.trim()) {
          draft.ccRaw = cc.normalized;
          ccEl.value = cc.normalized;
        }
        syncValidation();
      });
    }
    if (subjEl) {
      subjEl.addEventListener("input", () => {
        draft.subject = subjEl.value;
      });
    }
    if (bodyEl) {
      bodyEl.addEventListener("input", () => {
        draft.body = bodyEl.value;
        syncValidation();
      });
    }
    syncValidation();
  }

  function buildQuickMailMessage(ticketCode, draft, opts) {
    const code = normTicketCode(ticketCode);
    const cc = parseCc(draft.ccRaw || "");
    const cleanSubj = sanitizeDelims(draft.subject || "").trim();
    const cleanBody = sanitizeDelims(draft.body || "");
    const subjLabel = cleanSubj || "để trống";
    const isCloseSource = Boolean(opts && opts.source === "ilvg_close_ticket");
    const metaParts = [];
    if (isCloseSource) metaParts.push("từ màn đóng ticket");
    if (cc.list.length) metaParts.push(`cc: ${cc.list.join(", ")}`);
    metaParts.push(`tiêu đề: ${subjLabel}`);
    const meta = metaParts.join("; ");

    if (!isCloseSource) {
      return {
        text: `Gửi mail cho requester ticket #${code} (${meta}):\n<<<\n${cleanBody}\n>>>`,
        context: {
          confirmed: true,
          action: "gui_mail_nhanh",
          ticketCode: code,
          cc: cc.list,
          subject: cleanSubj,
          body: cleanBody,
        },
      };
    }

    const selectedCodes = Array.isArray(opts.selectedCodes) ? opts.selectedCodes.map(normTicketCode).filter(Boolean) : [];
    const rawRes = Array.isArray(opts.resolutions) ? opts.resolutions : [];
    const resolutions = rawRes
      .filter((r) => r && r.ticketCode)
      .map((r) => ({ ticketCode: normTicketCode(r.ticketCode), resolution: sanitizeDelims(r.resolution || "") }));
    const selLine = selectedCodes.length
      ? `Giữ lựa chọn trên màn, chưa đóng ticket: ${selectedCodes.map((c) => "#" + c).join(", ")}.`
      : "Giữ lựa chọn trên màn, chưa đóng ticket: không có.";
    const lines = [
      `Gửi mail cho requester ticket #${code} (${meta}):`,
      "<<<",
      cleanBody,
      ">>>",
      selLine,
    ];
    resolutions.forEach((r) => {
      lines.push(`Kết quả xử lý đã sửa của #${r.ticketCode}:`);
      lines.push("<<<");
      lines.push(r.resolution);
      lines.push(">>>");
    });
    return {
      text: lines.join("\n"),
      context: {
        confirmed: true,
        action: "gui_mail_nhanh",
        source: "ilvg_close_ticket",
        ticketCode: code,
        cc: cc.list,
        subject: cleanSubj,
        body: cleanBody,
        selectedCodes,
        resolutions,
      },
    };
  }

  async function sendQuickMail(ticketCode, draft, opts) {
    const code = normTicketCode(ticketCode);
    const payload = buildQuickMailMessage(code, draft, opts);
    await updateModelContext(
      `Technician chuyển yêu cầu gửi mail cho requester ticket #${code}`,
      payload.context
    );
    return sendMessage(payload.text, true);
  }

  function restoreBodyMinHeight() {
    if (savedBodyMinHeight !== null && document.body) {
      document.body.style.minHeight = savedBodyMinHeight;
      savedBodyMinHeight = null;
      notifySize(true);
    }
  }

  function positionOverlay(overlayEl, anchorEl) {
    if (!overlayEl || !anchorEl) return;
    if (savedBodyMinHeight === null) {
      savedBodyMinHeight = document.body.style.minHeight || "";
    }
    // Temporarily measure overlay at origin
    overlayEl.style.top = "0px";
    overlayEl.style.left = "0px";
    const aRect = anchorEl.getBoundingClientRect();
    const oRect = overlayEl.getBoundingClientRect();
    const scrollX = window.scrollX || document.documentElement.scrollLeft || 0;
    const scrollY = window.scrollY || document.documentElement.scrollTop || 0;
    const docW = Math.max(document.documentElement.clientWidth || 0, window.innerWidth || 0, 320);
    const margin = 8;

    let left = aRect.right + scrollX - oRect.width;
    if (left < margin + scrollX) left = margin + scrollX;
    if (left + oRect.width > docW + scrollX - margin) {
      left = Math.max(margin + scrollX, docW + scrollX - oRect.width - margin);
    }

    const spaceBelow = (document.documentElement.clientHeight || window.innerHeight || 0) - aRect.bottom;
    const spaceAbove = aRect.top;
    let top = aRect.bottom + scrollY + 6;
    if (spaceBelow < oRect.height + 16 && spaceAbove >= oRect.height + 16) {
      top = aRect.top + scrollY - oRect.height - 6;
    }
    if (top < margin) top = margin;

    overlayEl.style.left = Math.round(left) + "px";
    overlayEl.style.top = Math.round(top) + "px";

    const neededH = Math.ceil(top + oRect.height + 20);
    const curBodyH = Math.ceil(document.body.getBoundingClientRect().height || 0);
    if (neededH > curBodyH) {
      document.body.style.minHeight = neededH + "px";
    }
    notifySize(true);
  }

  function safeHttpUrl(url) {
    try {
      const u = new URL(String(url));
      if (u.protocol === "https:" || u.protocol === "http:") return u.toString();
    } catch (_e) {}
    return "";
  }

  function sdpTicketUrl(ticketId, template) {
    const id = String(ticketId || "").trim();
    if (!id) return "";
    const tpl = template || DEFAULT_SDP_URL;
    return safeHttpUrl(tpl.replace("{id}", encodeURIComponent(id)));
  }

  function post(msg) {
    if (window.parent && window.parent !== window) {
      window.parent.postMessage(msg, "*");
    }
  }

  function request(method, params) {
    return new Promise((resolve, reject) => {
      const id = nextId++;
      const timer = setTimeout(() => {
        if (pending.has(id)) {
          pending.delete(id);
          reject(new Error("Host timeout for " + method));
        }
      }, 20000);
      pending.set(id, { resolve, reject, timer });
      post({ jsonrpc: "2.0", id, method, params: params || {} });
    });
  }

  function notify(method, params) {
    post({ jsonrpc: "2.0", method, params: params || {} });
  }

  function applyHostContext(ctx) {
    if (!ctx || typeof ctx !== "object") return;
    hostContext = Object.assign({}, hostContext, ctx);
    if (ctx.theme === "dark" || ctx.theme === "light") {
      document.documentElement.setAttribute("data-theme", ctx.theme);
    }
    if (ctx.styles && ctx.styles.variables && typeof ctx.styles.variables === "object") {
      const root = document.documentElement;
      Object.entries(ctx.styles.variables).forEach(([k, v]) => {
        if (k.startsWith("--") && typeof v === "string") {
          root.style.setProperty(k, v);
        }
      });
    }
    const isFull = hostContext.displayMode === "fullscreen";
    ["btn-display-mode", "btn-display-mode-mail"].forEach((id) => {
      const dmBtn = document.getElementById(id);
      if (dmBtn) {
        dmBtn.textContent = isFull ? "Thu gọn" : "Toàn màn hình";
        dmBtn.title = isFull ? "Chuyển về chế độ inline" : "Mở rộng toàn màn hình ở side pane";
      }
    });
    if (typeof callbacks.onContextChange === "function") {
      callbacks.onContextChange(hostContext);
    }
  }

  function notifySize(force) {
    const el = document.documentElement;
    const body = document.body;
    const w = Math.ceil(Math.max(el.scrollWidth || 0, body ? body.scrollWidth : 0));
    const h = Math.ceil(Math.max(body ? body.getBoundingClientRect().height : 0, body ? body.scrollHeight : 0)) + 2;
    if (!force && Math.abs(w - lastW) < 2 && Math.abs(h - lastH) < 2) return;
    lastW = w;
    lastH = h;
    notify("ui/notifications/size-changed", { width: w, height: h });
  }

  function scheduleSize() {
    if (sizeTimer) clearTimeout(sizeTimer);
    sizeTimer = setTimeout(() => notifySize(false), 60);
  }

  function showToast(text, isError) {
    const t = document.getElementById("ilvg-toast");
    if (!t) return;
    t.textContent = text;
    t.className = "toast show" + (isError ? " err" : "");
    clearTimeout(showToast._timer);
    showToast._timer = setTimeout(() => { t.className = "toast"; }, 4200);
    scheduleSize();
  }

  function parseToolResult(params) {
    if (!params || typeof params !== "object") return null;
    if (params.structuredContent && typeof params.structuredContent === "object") {
      return params.structuredContent;
    }
    if (Array.isArray(params.content)) {
      for (const block of params.content) {
        if (block && block.type === "text" && typeof block.text === "string") {
          try {
            const parsed = JSON.parse(block.text);
            if (parsed && typeof parsed === "object") return parsed;
          } catch (_e) {}
        }
      }
    }
    return null;
  }

  function onMessage(event) {
    const msg = event.data;
    if (!msg || typeof msg !== "object" || msg.jsonrpc !== "2.0") return;

    if (Object.prototype.hasOwnProperty.call(msg, "id") && !msg.method) {
      const entry = pending.get(msg.id);
      if (entry) {
        pending.delete(msg.id);
        clearTimeout(entry.timer);
        if (msg.error) entry.reject(new Error(msg.error.message || "RPC error"));
        else entry.resolve(msg.result);
      }
      return;
    }

    if (msg.method === "ui/resource-teardown") {
      post({ jsonrpc: "2.0", id: msg.id, result: {} });
      return;
    }

    if (msg.method === "ui/notifications/host-context-changed") {
      applyHostContext(msg.params);
      return;
    }
    if (msg.method === "ui/notifications/tool-input") {
      if (typeof callbacks.onToolInput === "function") {
        callbacks.onToolInput((msg.params && msg.params.arguments) || {});
      }
      scheduleSize();
      return;
    }
    if (msg.method === "ui/notifications/tool-result") {
      const data = parseToolResult(msg.params);
      if (typeof callbacks.onToolResult === "function") {
        callbacks.onToolResult(data, msg.params);
      }
      scheduleSize();
      return;
    }
  }

  async function init(opts) {
    callbacks = opts || {};
    window.addEventListener("message", onMessage);

    if (typeof ResizeObserver !== "undefined" && document.body) {
      new ResizeObserver(scheduleSize).observe(document.body);
    }

    try {
      const res = await request("ui/initialize", {
        appInfo: { name: callbacks.appName || "ilvg-mcp-app", version: "1.0.0" },
        appCapabilities: { availableDisplayModes: ["inline", "fullscreen"] },
        protocolVersion: PROTOCOL_VERSION,
      });
      initialized = true;
      if (res && res.hostContext) applyHostContext(res.hostContext);
      notify("ui/notifications/initialized", {});
    } catch (_err) {
      initialized = false;
    }
    scheduleSize();
  }

  async function callTool(name, args) {
    const res = await request("tools/call", { name, arguments: args || {} });
    return parseToolResult(res) || res;
  }

  async function readResource(uri) {
    return request("resources/read", { uri });
  }

  async function sendMessage(text, suppressDefaultToast) {
    const payload = {
      role: "user",
      content: [{ type: "text", text: String(text) }],
    };
    try {
      const res = await request("ui/message", payload);
      if (res && res.isError) {
        showToast("Host từ chối gửi tin nhắn.", true);
        return false;
      }
      if (!suppressDefaultToast) showToast("Đã gửi yêu cầu vào cuộc trò chuyện.");
      return true;
    } catch (err) {
      showToast("Không gửi được tin nhắn: " + err.message, true);
      return false;
    }
  }

  async function updateModelContext(text, structuredContent) {
    const params = {};
    if (text) params.content = [{ type: "text", text: String(text) }];
    if (structuredContent && typeof structuredContent === "object") {
      params.structuredContent = structuredContent;
    }
    try {
      await request("ui/update-model-context", params);
      return true;
    } catch (_e) {
      return false;
    }
  }

  async function openLink(url) {
    const safe = safeHttpUrl(url);
    if (!safe) {
      showToast("Liên kết không hợp lệ (chỉ hỗ trợ HTTP/HTTPS).", true);
      return false;
    }
    try {
      const res = await request("ui/open-link", { url: safe });
      if (res && res.isError) {
        showToast("Host không cho phép mở liên kết ngoài.", true);
        return false;
      }
      return true;
    } catch (_e) {
      showToast("Không mở được liên kết qua host.", true);
      return false;
    }
  }

  async function toggleDisplayMode() {
    const target = hostContext.displayMode === "fullscreen" ? "inline" : "fullscreen";
    try {
      const res = await request("ui/request-display-mode", { mode: target });
      applyHostContext({ displayMode: (res && res.mode) || target });
    } catch (_e) {
      showToast("Host hiện chưa hỗ trợ đổi chế độ hiển thị.", true);
    }
  }

  function setErrors(list) {
    const btn = document.getElementById("ilvg-err-btn");
    const tip = document.getElementById("ilvg-err-tip");
    const cnt = document.getElementById("ilvg-err-count");
    const icon = document.getElementById("ilvg-err-svg");
    if (!btn || !tip || !cnt || !icon) return;
    const errs = (Array.isArray(list) ? list : [list])
      .map((e) => String(e || "").trim())
      .filter(Boolean);
    if (!errs.length) {
      btn.className = "err-icon-btn";
      btn.setAttribute("aria-label", "Không có lỗi");
      cnt.textContent = "";
      icon.innerHTML = `<path d="M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20Z" fill="none" stroke="currentColor" stroke-width="2"/><path d="m8.5 12.5 2.5 2.5 4.5-5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>`;
      tip.className = "err-tooltip";
      tip.innerHTML = `<div class="err-tooltip-title">Trạng thái: Bình thường</div><div>Không ghi nhận lỗi hệ thống.</div>`;
    } else {
      btn.className = "err-icon-btn has-error";
      btn.setAttribute("aria-label", `Có ${errs.length} lỗi — rê chuột để xem chi tiết`);
      cnt.textContent = String(errs.length);
      icon.innerHTML = `<path d="M10.29 3.86 1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0Z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/><path d="M12 9v4M12 17h.01" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>`;
      tip.className = "err-tooltip has-error";
      tip.innerHTML =
        `<div class="err-tooltip-title">Phát hiện ${errs.length} lỗi:</div>` +
        errs.map((e) => `<div class="err-tooltip-item">• ${esc(e)}</div>`).join("");
    }
  }

  function setupQuickMailScreen() {
    const mainView = document.getElementById("ilvg-main-view");
    const mailView = document.getElementById("ilvg-mail-view");
    const openBtn = document.getElementById("btn-quick-mail");
    if (!mainView || !mailView || !openBtn) {
      return { setTargets: () => {} };
    }

    let targets = [];
    let drafts = {};
    let activeCode = "";
    let isOpen = false;
    let savedScrollY = 0;

    function getOrCreateDraft(code) {
      if (!drafts[code]) {
        drafts[code] = { ccRaw: "", subject: "", body: DEFAULT_MAIL_BODY, sent: false, sending: false };
      }
      return drafts[code];
    }

    function renderMailScreen() {
      if (!targets.length) return;
      if (!targets.some((t) => t.ticketCode === activeCode)) {
        activeCode = targets[0].ticketCode;
      }
      const activeTarget = targets.find((t) => t.ticketCode === activeCode) || targets[0];
      const draft = getOrCreateDraft(activeTarget.ticketCode);
      const isFull = hostContext.displayMode === "fullscreen";
      const selectorHtml = targets.length === 1
        ? `<div class="qm-to"><strong>Ticket #${esc(activeTarget.ticketCode)}</strong></div>`
        : `<div class="field"><label for="qms-ticket-sel">Ticket</label>
            <select id="qms-ticket-sel" class="select">
              ${targets.map((t) => {
                const d = drafts[t.ticketCode];
                const tag = d && d.sent ? " (Đã chuyển cho agent)" : "";
                return `<option value="${esc(t.ticketCode)}" ${t.ticketCode === activeCode ? "selected" : ""}>#${esc(t.ticketCode)}${tag}</option>`;
              }).join("")}
            </select>
          </div>`;

      mailView.innerHTML = `
        <div class="header">
          <div class="qm-screen-head-left">
            <button type="button" class="icon-btn hdr-icon" id="qms-back-top" aria-label="Quay lại" data-tip="Quay lại">${ICONS.backArrow}</button>
            <h1 class="header-title">Gửi mail cho requester</h1>
          </div>
          <div class="header-actions">
            <button type="button" class="btn btn-sm" id="btn-display-mode-mail">${isFull ? "Thu gọn" : "Toàn màn hình"}</button>
          </div>
        </div>
        <div class="card" style="display:flex;flex-direction:column;gap:9px">
          ${selectorHtml}
          ${renderMailFormHtml("qms", activeTarget, draft)}
        </div>
        <div class="footer-bar">
          <span class="footer-meta">${draft.sent ? "Đã chuyển cho agent" : "Bấm Gửi mail sẽ chuyển cho agent gửi ngay"}</span>
          <div class="btn-row">
            <button type="button" class="btn" id="qms-back-btn">Quay lại</button>
            <button type="button" class="btn btn-primary" id="qms-send-btn" disabled>Gửi mail</button>
          </div>
        </div>
      `;

      const dmMail = document.getElementById("btn-display-mode-mail");
      if (dmMail) dmMail.addEventListener("click", toggleDisplayMode);
      document.getElementById("qms-back-top").addEventListener("click", closeScreen);
      document.getElementById("qms-back-btn").addEventListener("click", closeScreen);

      const sel = document.getElementById("qms-ticket-sel");
      if (sel) {
        sel.addEventListener("change", () => {
          activeCode = sel.value;
          renderMailScreen();
          notifySize(true);
        });
      }

      const sendBtn = document.getElementById("qms-send-btn");
      bindMailForm("qms", draft, sendBtn);

      sendBtn.addEventListener("click", async () => {
        if (!canSendQuickMailDraft(draft)) return;
        draft.sending = true;
        sendBtn.disabled = true;
        const ok = await sendQuickMail(activeTarget.ticketCode, draft);
        draft.sending = false;
        if (ok) {
          draft.sent = true;
          closeScreen();
          showToast("Đã chuyển mail cho agent gửi");
        } else {
          renderMailScreen();
        }
      });
    }

    function openScreen() {
      if (!targets.length || isOpen) return;
      savedScrollY = window.scrollY || document.documentElement.scrollTop || 0;
      isOpen = true;
      mainView.style.display = "none";
      mailView.style.display = "flex";
      mailView.style.flexDirection = "column";
      mailView.style.gap = "12px";
      renderMailScreen();
      window.scrollTo(0, 0);
      notifySize(true);
    }

    function closeScreen() {
      if (!isOpen) return;
      isOpen = false;
      mailView.style.display = "none";
      mainView.style.display = "flex";
      mainView.style.flexDirection = "column";
      mainView.style.gap = "12px";
      window.scrollTo(0, savedScrollY);
      openBtn.focus();
      notifySize(true);
    }

    openBtn.addEventListener("click", openScreen);
    document.addEventListener("keydown", (ev) => {
      if (ev.key === "Escape" && isOpen) {
        ev.preventDefault();
        closeScreen();
      }
    });

    function setTargets(list) {
      const seen = new Set();
      targets = [];
      (Array.isArray(list) ? list : []).forEach((item) => {
        const code = normTicketCode(item && item.ticketCode);
        if (!code || seen.has(code)) return;
        seen.add(code);
        targets.push({
          ticketCode: code,
          requesterName: String((item && item.requesterName) || "").trim(),
          requesterEmail: String((item && item.requesterEmail) || "").trim(),
        });
      });
      openBtn.style.display = targets.length ? "inline-flex" : "none";
      if (!targets.length && isOpen) closeScreen();
      if (isOpen && targets.length) renderMailScreen();
    }

    return { setTargets, isOpen: () => isOpen, close: closeScreen };
  }

  function buildPageItems(current, total) {
    if (total <= 5) {
      const arr = [];
      for (let i = 1; i <= total; i++) arr.push(i);
      return arr;
    }
    if (current <= 2) return [1, 2, "...", total];
    if (current === 3) return [1, 2, 3, 4, "...", total];
    if (current >= total - 1) return [1, "...", total - 1, total];
    if (current === total - 2) return [1, "...", total - 3, total - 2, total - 1, total];
    return [1, "...", current - 1, current, current + 1, "...", total];
  }

  function renderPager(pagerEl, currentPage, totalPages, onPage) {
    if (!pagerEl) return;
    const items = buildPageItems(currentPage, totalPages);
    const parts = [];
    if (currentPage > 1) {
      parts.push(
        `<button type="button" class="pg-btn" data-page="${currentPage - 1}" aria-label="Trang trước">` +
        `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m15 6-6 6 6 6" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>` +
        `</button>`
      );
    }
    items.forEach((it) => {
      if (it === "...") {
        parts.push(`<span class="pg-ellipsis" aria-hidden="true">...</span>`);
      } else {
        const active = it === currentPage;
        parts.push(
          `<button type="button" class="pg-btn ${active ? "active" : ""}" data-page="${it}" ${active ? 'aria-current="page"' : ""}>${it}</button>`
        );
      }
    });
    if (currentPage < totalPages) {
      parts.push(
        `<button type="button" class="pg-btn" data-page="${currentPage + 1}" aria-label="Trang sau">` +
        `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m9 6 6 6-6 6" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>` +
        `</button>`
      );
    }
    pagerEl.innerHTML = parts.join("");
    pagerEl.querySelectorAll(".pg-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const p = Number(btn.getAttribute("data-page"));
        if (!Number.isFinite(p) || p === currentPage || p < 1 || p > totalPages) return;
        if (typeof onPage === "function") onPage(p);
      });
    });
  }

  window.ILVGMcpApp = {
    init,
    esc,
    normTicketCode,
    ICONS,
    DEFAULT_MAIL_BODY,
    sanitizeDelims,
    parseCc,
    canSendQuickMailDraft,
    renderMailFormHtml,
    bindMailForm,
    sendQuickMail,
    buildPageItems,
    renderPager,
    positionOverlay,
    restoreBodyMinHeight,
    setupQuickMailScreen,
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
  };
})();
"""
    .replace("__PROTOCOL_VERSION__", MCP_APPS_PROTOCOL_VERSION)
    .replace("__DEFAULT_SDP_URL__", SDP_REQUEST_URL_TEMPLATE)
)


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


QUICK_MAIL_BTN_HTML = (
    '<button type="button" class="icon-btn hdr-icon" id="btn-quick-mail" '
    'style="display:none" aria-label="Gửi mail cho requester" data-tip="Gửi mail cho requester">'
    '<svg viewBox="0 0 24 24" aria-hidden="true">'
    '<rect x="3" y="5" width="18" height="14" rx="2" fill="none" stroke="currentColor" stroke-width="1.8"/>'
    '<path d="m3.5 7 8.5 6 8.5-6" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>'
    '</svg>'
    '</button>'
)


def build_mcp_app_html(
    title: str,
    body_html: str,
    app_css: str,
    app_js: str,
    enable_quick_mail: bool = False,
) -> str:
    """Wrap body, styles, and script into a valid standalone MCP App HTML document."""
    safe_title = escape(title)
    if "<!--err-icon-->" in body_html:
        body_html = body_html.replace("<!--err-icon-->", ERROR_ICON_HTML, 1)
    elif 'id="btn-display-mode"' in body_html:
        insert = ERROR_ICON_HTML + ("\n    " + QUICK_MAIL_BTN_HTML if enable_quick_mail else "")
        body_html = body_html.replace(
            '<button type="button" class="btn btn-sm" id="btn-display-mode"',
            insert + '\n    <button type="button" class="btn btn-sm" id="btn-display-mode"',
            1,
        )
    if enable_quick_mail:
        content_html = (
            f'<div id="ilvg-main-view" style="display:flex;flex-direction:column;gap:12px">\n    {body_html}\n    </div>'
            '\n    <div id="ilvg-mail-view" style="display:none"></div>'
        )
    else:
        content_html = body_html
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
    {content_html}
    <div id="ilvg-toast" class="toast" role="status" aria-live="polite"></div>
  </div>
  <script>{SHARED_JS}</script>
  <script>{app_js}</script>
</body>
</html>"""
