"""Integration tests for MCP JSON-RPC 2.0, Streamable HTTP, auth, and MCP Apps HTML resources."""

import json
import os
import sys
import threading
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from mcp_core.config import (  # noqa: E402
    DEFAULT_CSP,
    MCP_APPS_EXTENSION_ID,
    MCP_APPS_MIME_TYPE,
    UI_URIS,
)
from mcp_core.protocol import dispatch_payload  # noqa: E402
from server import create_server  # noqa: E402


def _rpc(method: str, params: dict | None = None, req_id: int = 1):
    status, body, sid = dispatch_payload(
        {"jsonrpc": "2.0", "id": req_id, "method": method, "params": params or {}}
    )
    return status, body, sid


def test_initialize_advertises_mcp_apps_extension():
    status, body, sid = _rpc(
        "initialize",
        {
            "protocolVersion": "2025-11-25",
            "capabilities": {
                "extensions": {
                    MCP_APPS_EXTENSION_ID: {"mimeTypes": [MCP_APPS_MIME_TYPE]}
                }
            },
            "clientInfo": {"name": "test-host", "version": "1.0"},
        },
    )
    assert status == 200
    assert sid
    ext = body["result"]["capabilities"]["extensions"][MCP_APPS_EXTENSION_ID]
    assert MCP_APPS_MIME_TYPE in ext["mimeTypes"]


def test_notification_returns_202():
    status, body, _ = dispatch_payload({"jsonrpc": "2.0", "method": "notifications/initialized"})
    assert status == 202
    assert body is None


def test_no_literal_newlines_in_js_quotes():
    """Guard against Python triple-quoted strings turning \\n into broken JS string literals."""
    import re
    from ui.preview_host import render_preview_host

    def scan(label, code):
        i = 0
        n = len(code)
        prev_sig = ""
        while i < n:
            ch = code[i]
            nxt = code[i + 1] if i + 1 < n else ""
            if ch == "/" and nxt == "/":
                while i < n and code[i] != "\n":
                    i += 1
                continue
            if ch == "/" and nxt == "*":
                i += 2
                while i + 1 < n and not (code[i] == "*" and code[i + 1] == "/"):
                    i += 1
                i += 2
                continue
            if ch == "/" and prev_sig in ("", "(", ",", "=", ":", "[", "!", "&", "|", "?", "{", ";", "\n"):
                i += 1
                while i < n:
                    if code[i] == "\\":
                        i += 2
                        continue
                    if code[i] == "/":
                        i += 1
                        while i < n and code[i].isalpha():
                            i += 1
                        break
                    i += 1
                prev_sig = "r"
                continue
            if ch in ('"', "'"):
                q = ch
                i += 1
                while i < n:
                    if code[i] == "\\":
                        i += 2
                        continue
                    assert code[i] != "\n", f"{label}: literal newline inside JS {q}...{q} string"
                    if code[i] == q:
                        i += 1
                        break
                    i += 1
                prev_sig = "s"
                continue
            if ch == "`":
                i += 1
                while i < n:
                    if code[i] == "\\":
                        i += 2
                        continue
                    if code[i] == "`":
                        i += 1
                        break
                    i += 1
                prev_sig = "s"
                continue
            if not ch.isspace():
                prev_sig = ch
            i += 1

    all_pages = [("preview_host", render_preview_host())]
    for name, uri in UI_URIS.items():
        _, rr, _ = _rpc("resources/read", {"uri": uri})
        all_pages.append((name, rr["result"]["contents"][0]["text"]))

    for label, html in all_pages:
        for idx, script in enumerate(re.findall(r"<script>(.*?)</script>", html, flags=re.S)):
            scan(f"{label}[{idx}]", script)


def test_tool_schemas_copilot_studio_compatible():
    """No union types and every array schema must declare items."""
    _, tools_resp, _ = _rpc("tools/list")
    tools = tools_resp["result"]["tools"]

    def check(obj, path):
        if isinstance(obj, dict):
            t = obj.get("type")
            assert not isinstance(t, list), f"Union type at {path}: {t}"
            if t == "array":
                assert isinstance(obj.get("items"), dict), f"Array missing items at {path}"
            for k, v in obj.items():
                check(v, f"{path}.{k}")
        elif isinstance(obj, list):
            for i, v in enumerate(obj):
                check(v, f"{path}[{i}]")

    for tool in tools:
        check(tool["inputSchema"], tool["name"])


def test_tools_list_and_ui_resources_contract():
    _, tools_resp, _ = _rpc("tools/list")
    tools = tools_resp["result"]["tools"]
    assert len(tools) == 9

    ui_tools = [t for t in tools if t["_meta"]["ui"].get("resourceUri")]
    app_only = [t for t in tools if t["_meta"]["ui"].get("visibility") == ["app"]]
    assert len(ui_tools) == 6
    assert len(app_only) == 3

    tool_names = {t["name"] for t in tools}
    assert "ilvg_mail_preview" in tool_names

    _, res_list_resp, _ = _rpc("resources/list")
    resources = res_list_resp["result"]["resources"]
    assert len(resources) == len(UI_URIS) == 6
    assert UI_URIS["mail_preview"] in {r["uri"] for r in resources}

    for uri in UI_URIS.values():
        status, read_resp, _ = _rpc("resources/read", {"uri": uri})
        assert status == 200
        item = read_resp["result"]["contents"][0]
        assert item["uri"] == uri
        assert item["mimeType"] == MCP_APPS_MIME_TYPE
        assert item["_meta"]["ui"]["csp"] == DEFAULT_CSP
        html = item["text"]
        assert html.startswith("<!DOCTYPE html>")
        assert "ui/initialize" in html
        assert "ui/notifications/initialized" in html
        assert "ui/notifications/tool-result" in html
        assert "ui/notifications/size-changed" in html
        # Strict self-contained check: no external CDN script/link tags
        assert "https://cdn." not in html
        assert "http://cdn." not in html


def test_tool_calls_end_to_end():
    _, r1, _ = _rpc(
        "tools/call",
        {
            "name": "ilvg_ticket_queue",
            "arguments": {
                "tickets": [
                    {"code": "1", "id": "1001", "subject": "Closed item", "status": "Closed"},
                    {"code": "2", "id": "1002", "subject": "Normal", "status": "Open", "isOverdue": False},
                    {"code": "3", "id": "1003", "subject": "Urgent", "status": "Open", "isOverdue": True},
                ]
            },
        },
    )
    sc = r1["result"]["structuredContent"]
    assert sc["totalActive"] == 2
    assert sc["tickets"][0]["code"] == "3"

    _, r2, _ = _rpc(
        "tools/call",
        {
            "name": "ilvg_validate_request_action",
            "arguments": {
                "mode": "cap_nhat_yeu_cau",
                "requests": [{"requestId": "99", "requestTypeId": 25, "action": "Hủy"}],
            },
        },
    )
    assert r2["result"]["structuredContent"]["valid"] is False

    # Ticket queue: Resolved + DA_XU_LY stays visible; Resolved + CHUA_XU_LY is excluded
    _, r_tq, _ = _rpc(
        "tools/call",
        {
            "name": "ilvg_ticket_queue",
            "arguments": {
                "pageSize": 15,
                "totalCount": 50,
                "hasMore": True,
                "tickets": [
                    {"code": "900001", "id": "1001", "subject": "Old closed", "status": "Resolved", "processStatus": "CHUA_XU_LY"},
                    {"code": "900002", "id": "1002", "subject": "Just done", "status": "Resolved", "processStatus": "DA_XU_LY", "processDetail": "Đã gán quyền"},
                    {"code": "900003", "id": "1003", "subject": "Open item", "status": "Open", "isOverdue": True},
                ],
            },
        },
    )
    tq_sc = r_tq["result"]["structuredContent"]
    assert [t["code"] for t in tq_sc["tickets"]] == ["900003", "900002"]
    assert tq_sc["totalActive"] == 1
    assert tq_sc["processedCount"] == 1
    assert tq_sc["totalCount"] == 50
    assert tq_sc["hasMore"] is True
    assert tq_sc["pageSize"] == 15

    # Mail preview tool contract
    _, r_mail, _ = _rpc(
        "tools/call",
        {
            "name": "ilvg_mail_preview",
            "arguments": {
                "mails": [
                    {"ticketCode": "900001", "requesterEmail": "a@example.com", "subject": "", "body": "Dong 1\nDong 2"},
                ]
            },
        },
    )
    assert r_mail["result"]["structuredContent"]["mails"][0]["ticketCode"] == "900001"
    assert "Dong 1\nDong 2" in r_mail["result"]["content"][0]["text"]

    # Status dashboard counts DA_GUI_MAIL + DA_GHI_NOTE in counts.mail
    _, r_sd, _ = _rpc(
        "tools/call",
        {
            "name": "ilvg_status_dashboard",
            "arguments": {
                "results": [
                    {"ticketCode": "900001", "status": "DA_GUI_MAIL", "detail": "Đã gửi", "mailBody": "Noi dung"},
                    {"ticketCode": "900002", "status": "DA_GHI_NOTE", "detail": "Bản cũ"},
                ]
            },
        },
    )
    assert r_sd["result"]["structuredContent"]["counts"]["mail"] == 2

    # Review builder passes through current object cleanly
    _, r_rb, _ = _rpc(
        "tools/call",
        {
            "name": "ilvg_review_builder",
            "arguments": {
                "mode": "edit_phase",
                "current": {"name": "Kỳ cũ", "status": "bat", "orgIds": "45002501"},
            },
        },
    )
    assert r_rb["result"]["structuredContent"]["current"]["name"] == "Kỳ cũ"

    _, r3, _ = _rpc("tools/call", {"name": "ilvg_list_templates", "arguments": {}})
    tpl_tools = {t["tool"] for t in r3["result"]["structuredContent"]["templates"]}
    assert len(tpl_tools) == 6
    assert "ilvg_mail_preview" in tpl_tools

    # All 6 UI tools must accept systemError, return it in structuredContent + fallback text,
    # and embed the shared header error icon + hover tooltip
    for tool_name, extra_args, uri in [
        ("ilvg_ticket_queue", {"tickets": []}, UI_URIS["ticket_queue"]),
        ("ilvg_permission_preview", {"tickets": []}, UI_URIS["permission_preview"]),
        ("ilvg_request_action_preview", {"mode": "cap_nhat_yeu_cau", "requests": []}, UI_URIS["request_action"]),
        ("ilvg_review_builder", {"mode": "create_form"}, UI_URIS["review_builder"]),
        ("ilvg_mail_preview", {"mails": []}, UI_URIS["mail_preview"]),
        ("ilvg_status_dashboard", {"results": []}, UI_URIS["status_dashboard"]),
    ]:
        err_msg = "Mã CSRF không khớp, cần cập nhật tham số csrf của connector ilvg-admin-connector-v2."
        _, resp, _ = _rpc("tools/call", {"name": tool_name, "arguments": {**extra_args, "systemError": err_msg}})
        assert resp["result"]["structuredContent"]["systemError"] == err_msg
        assert err_msg in resp["result"]["content"][0]["text"]
        _, rr, _ = _rpc("resources/read", {"uri": uri})
        html = rr["result"]["contents"][0]["text"]
        assert 'id="ilvg-err-wrap"' in html
        assert 'id="ilvg-err-tip"' in html
        assert "err-wrap:hover .err-tooltip" in html

    # New optional mailTargets & requesterEmail schemas and structuredContent passthrough
    _, r_tq_mail, _ = _rpc(
        "tools/call",
        {
            "name": "ilvg_ticket_queue",
            "arguments": {
                "tickets": [
                    {
                        "code": "900010",
                        "subject": "Test email",
                        "status": "Open",
                        "requesterName": "Nguyễn A",
                        "requesterEmail": "a@example.com",
                    }
                ]
            },
        },
    )
    assert r_tq_mail["result"]["structuredContent"]["tickets"][0]["requesterEmail"] == "a@example.com"

    sample_targets = [{"ticketCode": "900010", "requesterName": "Nguyễn A", "requesterEmail": "a@example.com"}]
    for tool_name, args, uri in [
        ("ilvg_permission_preview", {"tickets": [], "mailTargets": sample_targets}, UI_URIS["permission_preview"]),
        ("ilvg_request_action_preview", {"mode": "cap_nhat_yeu_cau", "requests": [], "mailTargets": sample_targets}, UI_URIS["request_action"]),
        ("ilvg_review_builder", {"mode": "create_phase", "mailTargets": sample_targets}, UI_URIS["review_builder"]),
    ]:
        _, mt_resp, _ = _rpc("tools/call", {"name": tool_name, "arguments": args})
        assert mt_resp["result"]["structuredContent"]["mailTargets"] == sample_targets
        _, rr, _ = _rpc("resources/read", {"uri": uri})
        html = rr["result"]["contents"][0]["text"]
        assert 'id="btn-quick-mail"' in html
        assert 'id="ilvg-main-view"' in html
        assert 'id="ilvg-mail-view"' in html
        assert html.index('id="ilvg-err-wrap"') < html.index('id="btn-quick-mail"') < html.index('id="btn-display-mode"')

    # Missing arguments must return empty lists (never mock data)
    for tool_name, field in [
        ("ilvg_ticket_queue", "tickets"),
        ("ilvg_permission_preview", "tickets"),
        ("ilvg_request_action_preview", "requests"),
        ("ilvg_mail_preview", "mails"),
        ("ilvg_status_dashboard", "results"),
    ]:
        _, empty_resp, _ = _rpc("tools/call", {"name": tool_name, "arguments": {}})
        assert empty_resp["result"]["structuredContent"][field] == []


def test_live_http_server_and_api_key_auth():
    os.environ["MCP_API_KEY"] = "secret-test-key"
    httpd = create_server("127.0.0.1", 0)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        # /health is public
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/health") as resp:
            assert resp.status == 200
            data = json.loads(resp.read().decode("utf-8"))
            assert data["uiResourcesCount"] == 6
            assert data["toolsCount"] == 9

        # /preview returns host test console HTML (no mock-args endpoint)
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/preview") as resp:
            assert resp.status == 200
            assert "Host Test Console" in resp.read().decode("utf-8")

        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/mock-args")
            raise AssertionError("Expected 404")
        except urllib.error.HTTPError as err:
            assert err.code == 404

        # GET /mcp returns 405
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/mcp")
            raise AssertionError("Expected 405")
        except urllib.error.HTTPError as err:
            assert err.code == 405

        # POST /mcp without API key -> 401
        req_no_key = urllib.request.Request(
            f"http://127.0.0.1:{port}/mcp",
            data=json.dumps({"jsonrpc": "2.0", "id": 1, "method": "ping"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            urllib.request.urlopen(req_no_key)
            raise AssertionError("Expected 401")
        except urllib.error.HTTPError as err:
            assert err.code == 401

        # POST /mcp with valid X-API-Key -> 200
        req_ok = urllib.request.Request(
            f"http://127.0.0.1:{port}/mcp",
            data=json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}).encode("utf-8"),
            headers={"Content-Type": "application/json", "X-API-Key": "secret-test-key"},
            method="POST",
        )
        with urllib.request.urlopen(req_ok) as resp:
            assert resp.status == 200
            payload = json.loads(resp.read().decode("utf-8"))
            assert len(payload["result"]["tools"]) == 9
    finally:
        httpd.shutdown()
        httpd.server_close()
        os.environ.pop("MCP_API_KEY", None)
