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
    assert len(tools) == 10

    ui_tools = [t for t in tools if t["_meta"]["ui"].get("resourceUri")]
    app_only = [t for t in tools if t["_meta"]["ui"].get("visibility") == ["app"]]
    assert len(ui_tools) == 7
    assert len(app_only) == 3

    tool_names = {t["name"] for t in tools}
    assert "ilvg_mail_preview" in tool_names
    assert "ilvg_close_ticket" in tool_names

    _, res_list_resp, _ = _rpc("resources/list")
    resources = res_list_resp["result"]["resources"]
    assert len(resources) == len(UI_URIS) == 7
    assert UI_URIS["mail_preview"] in {r["uri"] for r in resources}
    assert UI_URIS["close_ticket"] in {r["uri"] for r in resources}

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
    assert len(tpl_tools) == 7
    assert "ilvg_mail_preview" in tpl_tools
    assert "ilvg_close_ticket" in tpl_tools

    # All 7 UI tools must accept systemError, return it in structuredContent + fallback text,
    # and embed the shared header error icon + hover tooltip
    for tool_name, extra_args, uri in [
        ("ilvg_ticket_queue", {"tickets": []}, UI_URIS["ticket_queue"]),
        ("ilvg_permission_preview", {"tickets": []}, UI_URIS["permission_preview"]),
        ("ilvg_request_action_preview", {"mode": "cap_nhat_yeu_cau", "requests": []}, UI_URIS["request_action"]),
        ("ilvg_review_builder", {"mode": "create_form"}, UI_URIS["review_builder"]),
        ("ilvg_mail_preview", {"mails": []}, UI_URIS["mail_preview"]),
        ("ilvg_close_ticket", {"tickets": []}, UI_URIS["close_ticket"]),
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
        ("ilvg_close_ticket", "tickets"),
        ("ilvg_status_dashboard", "results"),
    ]:
        _, empty_resp, _ = _rpc("tools/call", {"name": tool_name, "arguments": {}})
        assert empty_resp["result"]["structuredContent"][field] == []


def test_close_ticket_rules_and_fallbacks():
    # Schema must drop mailSent and declare all v1 fields
    _, tools_resp, _ = _rpc("tools/list")
    ct_tool = next(t for t in tools_resp["result"]["tools"] if t["name"] == "ilvg_close_ticket")
    item_props = ct_tool["inputSchema"]["properties"]["tickets"]["items"]["properties"]
    assert "mailSent" not in item_props
    for fld in ("mailStatus", "mailDetail", "mailDraft", "currentResolution", "selected"):
        assert fld in item_props

    # All 9 rules + normalization + dedupe + order preservation + Closed kept + Resolved selectable
    _, resp, _ = _rpc(
        "tools/call",
        {
            "name": "ilvg_close_ticket",
            "arguments": {
                "tickets": [
                    {"code": " #900001 ", "subject": "Rule 1 closeStatus", "status": "Open", "processStatus": "DA_XU_LY", "closeStatus": "DA_DONG", "mailStatus": "DA_GUI", "mailDetail": "Đã gửi mail báo xử lý xong"},
                    {"code": "900001", "subject": "Duplicate skipped", "status": "Open", "processStatus": "DA_XU_LY"},
                    {"code": "", "subject": "Blank code skipped"},
                    {"code": "900002", "subject": "Rule 1 Closed", "status": "closed", "processStatus": "DA_XU_LY"},
                    {"code": "900003", "subject": "Rule 2 Canceled", "status": "Cancelled", "processStatus": "DA_XU_LY"},
                    {"code": "900004", "subject": "Rule 3 KHONG_RO", "status": "Open", "closeStatus": "KHONG_RO", "closeDetail": "Hết thời gian chờ", "mailStatus": "KHONG_RO"},
                    {"code": "900005", "subject": "Rule 4 LOI", "status": "Resolved", "processStatus": "DA_XU_LY", "closeStatus": "LOI", "closeDetail": "Ticket không gán cho bạn", "mailStatus": "LOI", "mailDetail": "Lỗi SMTP"},
                    {"code": "900006", "subject": "Rule 5 Resolved DA_XU_LY", "status": "Resolved", "processStatus": "DA_XU_LY", "currentResolution": "Đã gán quyền HR", "mailDraft": "Dong 1\nDong 2"},
                    {"code": "900007", "subject": "Rule 6 CHO_XAC_NHAN", "status": "Open", "processStatus": "CHO_XAC_NHAN"},
                    {"code": "900008", "subject": "Rule 7 CAN_BAN_XEM", "status": "Open", "processStatus": "CAN_BAN_XEM"},
                    {"code": "900009", "subject": "Rule 8 LOI", "status": "Open", "processStatus": "LOI"},
                    {"code": "900010", "subject": "Rule 9 unknown", "status": "Open", "processStatus": "LA_HOAC", "closeStatus": "KHONG_HOP_LE", "mailStatus": "LA_HOAC"},
                ]
            },
        },
    )
    sc = resp["result"]["structuredContent"]
    assert sc["title"] == "Đóng ticket"
    assert sc["pageSize"] == 15
    assert sc["maxSelect"] == 10
    rows = {r["code"]: r for r in sc["tickets"]}
    assert list(rows.keys()) == [f"90000{i}" for i in range(1, 10)] + ["900010"]
    assert "mailSent" not in rows["900001"]
    assert rows["900001"]["mailStatus"] == "DA_GUI"
    assert rows["900001"]["mailDetail"] == "Đã gửi mail báo xử lý xong"
    assert rows["900004"]["mailStatus"] == "KHONG_RO"
    assert rows["900005"]["mailStatus"] == "LOI"
    assert rows["900006"]["currentResolution"] == "Đã gán quyền HR"
    assert rows["900006"]["mailDraft"] == "Dong 1\nDong 2"
    assert rows["900010"]["mailStatus"] == "CHUA_GUI"
    assert rows["900001"]["subject"] == "Rule 1 closeStatus"
    assert (rows["900001"]["selectable"], rows["900001"]["preselected"], rows["900001"]["warning"]) == (False, False, "")
    assert (rows["900002"]["selectable"], rows["900002"]["preselected"], rows["900002"]["warning"]) == (False, False, "")
    assert (rows["900003"]["selectable"], rows["900003"]["preselected"], rows["900003"]["warning"]) == (False, False, "Ticket đã hủy")
    assert (rows["900004"]["selectable"], rows["900004"]["preselected"], rows["900004"]["warning"]) == (False, False, "Chưa rõ đã đóng chưa, kiểm tra trên ServiceDesk Plus")
    assert (rows["900005"]["selectable"], rows["900005"]["preselected"], rows["900005"]["warning"]) == (True, False, "")
    assert (rows["900006"]["selectable"], rows["900006"]["preselected"], rows["900006"]["warning"]) == (True, True, "")
    assert (rows["900007"]["selectable"], rows["900007"]["preselected"], rows["900007"]["warning"]) == (True, False, "Còn việc chờ xác nhận hoặc chờ gửi mail")
    assert (rows["900008"]["selectable"], rows["900008"]["preselected"], rows["900008"]["warning"]) == (True, False, "Agent chưa xử lý, cần bạn xem")
    assert (rows["900009"]["selectable"], rows["900009"]["preselected"], rows["900009"]["warning"]) == (True, False, "Agent xử lý bị lỗi")
    assert (rows["900010"]["selectable"], rows["900010"]["preselected"], rows["900010"]["warning"]) == (True, False, "Chưa xử lý")
    assert rows["900010"]["processStatus"] == "CHUA_XU_LY"
    assert rows["900010"]["closeStatus"] == "CHO_DONG"

    # Explicit selected=true only selects that ticket (ignores preselected)
    _, sel_only, _ = _rpc(
        "tools/call",
        {
            "name": "ilvg_close_ticket",
            "arguments": {
                "tickets": [
                    {"code": "900001", "status": "Open", "processStatus": "DA_XU_LY", "selected": True},
                    {"code": "900002", "status": "Open", "processStatus": "DA_XU_LY"},
                    {"code": "900003", "status": "Closed", "processStatus": "DA_XU_LY", "selected": True},
                ]
            },
        },
    )
    sel_rows = {r["code"]: r for r in sel_only["result"]["structuredContent"]["tickets"]}
    assert (sel_rows["900001"]["selected"], sel_rows["900001"]["preselected"]) == (True, True)
    assert (sel_rows["900002"]["selected"], sel_rows["900002"]["preselected"]) == (False, False)
    assert (sel_rows["900003"]["selected"], sel_rows["900003"]["preselected"]) == (False, False)

    # Single ticket with selected=false -> NOT preselected (overrides single-ticket rule)
    _, all_false, _ = _rpc(
        "tools/call",
        {
            "name": "ilvg_close_ticket",
            "arguments": {
                "tickets": [{"code": "900050", "status": "Open", "processStatus": "DA_XU_LY", "selected": False}]
            },
        },
    )
    af = all_false["result"]["structuredContent"]["tickets"][0]
    assert (af["selected"], af["preselected"]) == (False, False)

    # Single ticket in rules 5..9 (no selected field) -> preselected=True, warning kept
    _, single_resp, _ = _rpc(
        "tools/call",
        {
            "name": "ilvg_close_ticket",
            "arguments": {"tickets": [{"code": "900099", "subject": "Một ticket", "status": "Open", "processStatus": "CHUA_XU_LY"}]},
        },
    )
    one = single_resp["result"]["structuredContent"]["tickets"][0]
    assert one["selectable"] is True
    assert one["preselected"] is True
    assert one["warning"] == "Chưa xử lý"
    assert "selected" not in one

    # 20 DA_XU_LY tickets with maxSelect=10 -> only first 10 preselected
    many = [{"code": str(910000 + i), "subject": f"T{i}", "status": "Open", "processStatus": "DA_XU_LY"} for i in range(20)]
    _, many_resp, _ = _rpc("tools/call", {"name": "ilvg_close_ticket", "arguments": {"tickets": many, "maxSelect": 10}})
    many_rows = many_resp["result"]["structuredContent"]["tickets"]
    assert [r["preselected"] for r in many_rows] == [True] * 10 + [False] * 10

    # Selection-mode fallback text format (includes status + mail status suffix)
    _, sel_fb, _ = _rpc(
        "tools/call",
        {
            "name": "ilvg_close_ticket",
            "arguments": {
                "tickets": [
                    {"code": "900001", "subject": "Hủy đơn nghỉ phép", "status": "Open", "processStatus": "DA_XU_LY", "mailStatus": "DA_GUI"},
                    {"code": "900002", "subject": "Mở khóa công", "status": "Resolved", "processStatus": "DA_XU_LY", "mailStatus": "CHUA_GUI"},
                    {"code": "900003", "subject": "Lỗi ảnh đại diện", "status": "On Hold", "processStatus": "CAN_BAN_XEM", "mailStatus": "LOI"},
                ]
            },
        },
    )
    assert sel_fb["result"]["content"][0]["text"] == (
        "Chọn ticket cần đóng (3 ticket):\n"
        "- #900001 · Hủy đơn nghỉ phép · Open · Đã xử lý · Đã gửi mail\n"
        "- #900002 · Mở khóa công · Resolved · Đã xử lý · Chưa gửi mail\n"
        "- #900003 · Lỗi ảnh đại diện · On Hold · Cần bạn xem · Gửi mail lỗi"
    )

    # Result-mode fallback text format (at least one closeStatus != CHO_DONG)
    _, res_fb, _ = _rpc(
        "tools/call",
        {
            "name": "ilvg_close_ticket",
            "arguments": {
                "tickets": [
                    {"code": "900001", "subject": "Hủy đơn nghỉ phép", "status": "Closed", "processStatus": "DA_XU_LY", "closeStatus": "DA_DONG", "mailStatus": "DA_GUI"},
                    {"code": "900002", "subject": "Phân quyền QTNS", "status": "Resolved", "processStatus": "DA_XU_LY", "closeStatus": "LOI", "closeDetail": "Ticket không gán cho bạn", "mailStatus": "LOI"},
                    {"code": "900003", "subject": "Lỗi ảnh đại diện", "status": "Open", "processStatus": "CAN_BAN_XEM", "closeStatus": "CHO_DONG", "mailStatus": "KHONG_RO"},
                ]
            },
        },
    )
    assert res_fb["result"]["content"][0]["text"] == (
        "Đã đóng 1/3 ticket:\n"
        "- #900001 · Đã đóng · Đã gửi mail\n"
        "- #900002 · Chưa đóng được: Ticket không gán cho bạn · Gửi mail lỗi\n"
        "- #900003 · Chưa đóng · Chưa rõ mail"
    )

    # HTML safety & v1 contract checks on ui://ilvg/close-ticket.html
    _, rr, _ = _rpc("resources/read", {"uri": UI_URIS["close_ticket"]})
    html = rr["result"]["contents"][0]["text"]
    assert "localStorage" not in html
    assert "sessionStorage" not in html
    assert "alert(" not in html
    assert "confirm(" not in html
    assert "prompt(" not in html
    assert "<form" not in html.lower()
    assert 'id="ct-confirm-strip"' in html
    assert "Trạng thái ticket" in html
    assert ">Xử lý<" in html
    assert ">Thao tác<" in html
    assert ">Mail<" not in html
    assert "Kết quả xử lý" not in html
    assert "ct-edit-btn" not in html
    assert "ct-edit-ta" not in html
    assert "ct-col-res" not in html
    assert "ct-col-act" in html
    assert '<div class="act-group">${mailHtml}</div>' in html
    assert 'colspan="6"' in html
    assert "resolutions: []" in html
    assert "Kết quả xử lý đã sửa của" not in html
    assert "trong cuộc chat này" in html
    assert "từ màn đóng ticket" in html
    assert "Giữ lựa chọn trên màn, chưa đóng ticket:" in html
    assert "Đồng ý đóng các ticket:" in html
    assert "Chưa đóng ticket nào." in html
    assert "ICONS.mailUnsent" in html
    assert "ICONS.mailSent" in html
    assert "ICONS.mailError" in html
    assert "ICONS.mailUnknown" in html
    assert "t.mailSent" not in html
    assert "@media (max-width: 719px)" in html

    # inputSchema must still retain optional resolution & currentResolution for old agents
    assert "resolution" in item_props
    assert "currentResolution" in item_props

    # Confirm ilvg_ticket_queue popup dropped resolution input & message block while keeping mail checkbox
    import re as _re
    _, tq_rr, _ = _rpc("resources/read", {"uri": UI_URIS["ticket_queue"]})
    tq_html = tq_rr["result"]["contents"][0]["text"]
    tq_app_js = _re.findall(r"<script>(.*?)</script>", tq_html, flags=_re.S)[1]
    assert "ilvg_close_ticket" not in tq_app_js
    assert "sendQuickMail(code, draft)" in tq_app_js
    assert "popc-res" not in tq_app_js
    assert "popc-mail" in tq_app_js
    assert 'resolution: ""' in tq_app_js
    assert "Kết quả xử lý:" not in tq_app_js


def test_request_action_and_review_builder_business_ui():
    import re as _re
    _, ra_rr, _ = _rpc("resources/read", {"uri": UI_URIS["request_action"]})
    ra_html = ra_rr["result"]["contents"][0]["text"]
    ra_app_js = _re.findall(r"<script>(.*?)</script>", ra_html, flags=_re.S)[1]
    # Exact 7 standard request type dropdown labels + placeholder
    for lbl in (
        "Đăng ký nghỉ",
        "Công tác / đào tạo",
        "Thay đổi phân ca",
        "Sửa giờ vào - ra",
        "Nghỉ việc / chấm dứt HĐLĐ",
        "Làm thêm giờ (OT)",
        "Thay ảnh đại diện",
        "Chọn loại đơn",
        "Đã duyệt",
        "Đã hủy",
        "Không thành công",
        "Chưa rõ",
        "dd/MM/yyyy",
        "HH:mm",
    ):
        assert lbl in ra_app_js, f"Missing label in request_action: {lbl}"
    assert "Chọn đúng trạng thái đang có của đơn trên ILVG" in ra_app_js
    assert "state.statusEditable" in ra_app_js
    assert 'data-key="action"' not in ra_app_js
    assert "hasAnyUnselectedStatus()" in ra_app_js
    assert "hasAnyUnknownAction()" in ra_app_js
    assert "Chưa rõ thao tác" in ra_app_js
    assert 'r.action || "Hủy"' not in ra_app_js
    assert 'copy.newProcessStatusId = "4"' in ra_app_js
    assert "statusOptions: state.rawStatusOptions" in ra_app_js
    assert "requestTypeOptions: state.rawRequestTypeOptions" in ra_app_js

    # Verify ilvg_request_action_preview handles dynamic options & still blocks forbidden types
    _, dyn_resp, _ = _rpc(
        "tools/call",
        {
            "name": "ilvg_request_action_preview",
            "arguments": {
                "mode": "cap_nhat_yeu_cau",
                "statusOptions": [{"code": "12", "label": "Chờ HR"}, {"code": "2", "label": "Đã phê duyệt"}],
                "requestTypeOptions": [{"code": "30", "label": "Đơn mới"}, {"code": "1", "label": "Hack"}],
                "requests": [{"requestId": "999", "requestTypeId": "30", "action": "Cập nhật", "newProcessStatusId": "12"}],
            },
        },
    )
    dyn_sc = dyn_resp["result"]["structuredContent"]
    assert dyn_sc["statusOptions"] == [{"code": "12", "label": "Chờ HR"}, {"code": "2", "label": "Đã phê duyệt"}]
    assert dyn_sc["requestTypeOptions"] == [{"code": "30", "label": "Đơn mới"}]
    assert dyn_sc["validation"]["valid"] is True
    assert dyn_sc["validation"]["rows"][0]["newStatusLabel"] == "Chờ HR"
    assert dyn_sc["validation"]["rows"][0]["requestTypeName"] == "Đơn mới"
    # Column headers must drop (mã), (YYYYMMDD), (HHMMSS)
    assert "<th>Loại đơn</th>" in ra_html
    assert "<th>Ngày mới</th>" in ra_html
    assert "<th>Giờ mới</th>" in ra_html
    assert "(mã)" not in ra_html
    assert "(YYYYMMDD)" not in ra_html
    assert "(HHMMSS)" not in ra_html
    # ui/message must use labels, not raw requestTypeId/newProcessStatusId
    assert "loại ${getRequestTypeLabel(r)}, trạng thái ${getStatusLabel(r)}" in ra_app_js

    _, rb_rr, _ = _rpc("resources/read", {"uri": UI_URIS["review_builder"]})
    rb_html = rb_rr["result"]["contents"][0]["text"]
    rb_app_js = _re.findall(r"<script>(.*?)</script>", rb_html, flags=_re.S)[1]
    for lbl in (
        "Tắt / không đánh giá",
        "Nhân viên",
        "Lãnh đạo",
        "Đánh giá 360",
        "Chưa có tên (ID ${code})",
        "dd/MM/yyyy",
    ):
        assert lbl in rb_app_js, f"Missing label in review_builder: {lbl}"
    assert "(yyyy-MM-dd)" not in rb_html
    assert "(orgIds)" not in rb_html
    assert "(uid)" not in rb_html
    assert 'data-key="id"' not in rb_html
    assert "Thang điểm 360NF" not in rb_html
    assert "trạng thái ${statusLabel(f.status)}" in rb_app_js
    assert "Không có trong danh sách" in rb_app_js
    assert "Chưa hỗ trợ tạo trên thẻ" in rb_app_js
    assert "formTypeOptions: state.rawFormTypeOptions" in rb_app_js
    assert "reviewStreams: state.rawReviewStreams" in rb_app_js
    assert 'formType: ""' in rb_app_js
    assert 'reviewStreamCode: ""' in rb_app_js
    assert "if (!hasPrefillFt) state.form.formType = \"\";" in rb_app_js
    assert "if (!hasPrefillStream) state.form.reviewStreamCode = \"\";" in rb_app_js
    assert "Chọn loại biểu mẫu và luồng đánh giá để tiếp tục cấu hình." in rb_app_js

    # Verify ilvg_review_builder keeps only agent-sent reviewStreams & formTypeOptions (no mixing)
    _, rb_dyn, _ = _rpc(
        "tools/call",
        {
            "name": "ilvg_review_builder",
            "arguments": {
                "mode": "create_form",
                "formTypeOptions": [{"code": "NV", "label": "Nhân viên mới"}],
                "reviewStreams": [{"code": "1NF", "name": "1 cấp duyệt"}],
            },
        },
    )
    rb_sc = rb_dyn["result"]["structuredContent"]
    assert rb_sc["formTypeOptions"] == [{"code": "NV", "label": "Nhân viên mới"}]
    assert rb_sc["reviewStreams"] == [{"code": "1NF", "name": "1 cấp duyệt"}]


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
            assert data["uiResourcesCount"] == 7
            assert data["toolsCount"] == 10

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
            assert len(payload["result"]["tools"]) == 10
    finally:
        httpd.shutdown()
        httpd.server_close()
        os.environ.pop("MCP_API_KEY", None)
