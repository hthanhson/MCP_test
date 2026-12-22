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
    assert len(tools) == 8

    ui_tools = [t for t in tools if t["_meta"]["ui"].get("resourceUri")]
    app_only = [t for t in tools if t["_meta"]["ui"].get("visibility") == ["app"]]
    assert len(ui_tools) == 5
    assert len(app_only) == 3

    _, res_list_resp, _ = _rpc("resources/list")
    resources = res_list_resp["result"]["resources"]
    assert len(resources) == len(UI_URIS)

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

    _, r3, _ = _rpc("tools/call", {"name": "ilvg_list_templates", "arguments": {}})
    assert len(r3["result"]["structuredContent"]["templates"]) == 5

    # All 5 UI tools must accept systemError, return it in structuredContent + fallback text,
    # and embed the shared header error icon + hover tooltip
    for tool_name, extra_args, uri in [
        ("ilvg_ticket_queue", {"tickets": []}, UI_URIS["ticket_queue"]),
        ("ilvg_permission_preview", {"tickets": []}, UI_URIS["permission_preview"]),
        ("ilvg_request_action_preview", {"mode": "cap_nhat_yeu_cau", "requests": []}, UI_URIS["request_action"]),
        ("ilvg_review_builder", {"mode": "create_form"}, UI_URIS["review_builder"]),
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

    # Missing arguments must return empty lists (never mock data)
    for tool_name, field in [
        ("ilvg_ticket_queue", "tickets"),
        ("ilvg_permission_preview", "tickets"),
        ("ilvg_request_action_preview", "requests"),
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
            assert data["uiResourcesCount"] == 5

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
            assert len(payload["result"]["tools"]) == 8
    finally:
        httpd.shutdown()
        httpd.server_close()
        os.environ.pop("MCP_API_KEY", None)
