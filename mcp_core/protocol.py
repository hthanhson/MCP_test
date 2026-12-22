"""MCP JSON-RPC 2.0 dispatcher with Streamable HTTP & MCP Apps support."""

import hmac
import uuid
from typing import Any

from ui import render_ui_resource

from .config import (
    DEFAULT_CSP,
    MCP_APPS_EXTENSION_ID,
    MCP_APPS_MIME_TYPE,
    MCP_PROTOCOL_VERSION,
    SERVER_NAME,
    SERVER_VERSION,
    SUPPORTED_MCP_VERSIONS,
    get_api_key,
)
from .tools import TOOL_DEFS, TOOL_HANDLERS, get_ui_resources_metadata


def is_authorized(headers: dict[str, str]) -> bool:
    """Validate optional MCP_API_KEY via X-API-Key or Authorization Bearer header."""
    expected = get_api_key()
    if not expected:
        return True
    lower = {k.lower(): v for k, v in headers.items()}
    api_key = lower.get("x-api-key", "").strip()
    if api_key and hmac.compare_digest(api_key, expected):
        return True
    auth = lower.get("authorization", "").strip()
    if auth.lower().startswith("bearer "):
        token = auth[7:].strip()
        if token and hmac.compare_digest(token, expected):
            return True
    return False


def _jsonrpc_ok(req_id: Any, result: Any) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def _jsonrpc_err(req_id: Any, code: int, message: str, data: Any = None) -> dict[str, Any]:
    err: dict[str, Any] = {"code": code, "message": message}
    if data is not None:
        err["data"] = data
    return {"jsonrpc": "2.0", "id": req_id, "error": err}


def _handle_initialize(req_id: Any, params: dict[str, Any]) -> tuple[dict[str, Any], str]:
    client_version = str(params.get("protocolVersion") or "").strip()
    negotiated = client_version if client_version in SUPPORTED_MCP_VERSIONS else MCP_PROTOCOL_VERSION
    session_id = uuid.uuid4().hex
    result = {
        "protocolVersion": negotiated,
        "capabilities": {
            "tools": {"listChanged": False},
            "resources": {"subscribe": False, "listChanged": False},
            "extensions": {
                MCP_APPS_EXTENSION_ID: {
                    "mimeTypes": [MCP_APPS_MIME_TYPE],
                }
            },
        },
        "serverInfo": {
            "name": SERVER_NAME,
            "version": SERVER_VERSION,
            "title": "ILVG Agent Custom UI MCP Server",
        },
        "instructions": (
            "Server cung cấp các giao diện tương tác MCP Apps (text/html;profile=mcp-app) "
            "cho ILVG Agent trong Microsoft Copilot và Copilot Studio preview chat. "
            "Các UI không tự giữ cookie/token/OAuth; khi technician xác nhận trên UI, "
            "UI gửi kết quả qua ui/message để agent thực hiện bằng connector/flow hiện có."
        ),
    }
    return _jsonrpc_ok(req_id, result), session_id


def _handle_resources_read(req_id: Any, params: dict[str, Any]) -> dict[str, Any]:
    uri = str(params.get("uri") or "").strip()
    if not uri:
        return _jsonrpc_err(req_id, -32602, "Missing required parameter: uri")
    html = render_ui_resource(uri)
    if html is None:
        return _jsonrpc_err(req_id, -32002, f"Resource not found: {uri}")
    return _jsonrpc_ok(
        req_id,
        {
            "contents": [
                {
                    "uri": uri,
                    "mimeType": MCP_APPS_MIME_TYPE,
                    "text": html,
                    "_meta": {
                        "ui": {
                            "csp": DEFAULT_CSP,
                            "prefersBorder": True,
                            "availableDisplayModes": ["inline", "fullscreen"],
                            "preferredDisplayMode": "inline",
                        }
                    },
                }
            ]
        },
    )


def _handle_tools_call(req_id: Any, params: dict[str, Any]) -> dict[str, Any]:
    name = str(params.get("name") or "").strip()
    arguments = params.get("arguments")
    if arguments is None:
        arguments = {}
    if not isinstance(arguments, dict):
        return _jsonrpc_err(req_id, -32602, "Tool arguments must be an object")
    handler = TOOL_HANDLERS.get(name)
    if handler is None:
        return _jsonrpc_err(req_id, -32602, f"Unknown tool: {name}")
    try:
        return _jsonrpc_ok(req_id, handler(arguments))
    except Exception as exc:
        return _jsonrpc_ok(
            req_id,
            {
                "content": [{"type": "text", "text": f"Lỗi khi xử lý công cụ {name}: {exc}"}],
                "isError": True,
            },
        )


def dispatch_single(message: Any) -> tuple[dict[str, Any] | None, str | None]:
    """Process one JSON-RPC 2.0 message. Returns (response_or_none, new_session_id_or_none)."""
    if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
        return _jsonrpc_err(None, -32600, "Invalid JSON-RPC 2.0 request"), None

    method = message.get("method")
    has_id = "id" in message
    req_id = message.get("id")
    params = message.get("params") or {}
    if not isinstance(params, dict):
        return _jsonrpc_err(req_id, -32602, "params must be an object"), None

    if not isinstance(method, str) or not method:
        return _jsonrpc_err(req_id, -32600, "Missing method"), None

    # Notifications (no id) -> 202 Accepted with no JSON-RPC body
    if not has_id:
        return None, None

    if method == "initialize":
        return _handle_initialize(req_id, params)
    if method == "ping":
        return _jsonrpc_ok(req_id, {}), None
    if method == "tools/list":
        return _jsonrpc_ok(req_id, {"tools": TOOL_DEFS}), None
    if method == "tools/call":
        return _handle_tools_call(req_id, params), None
    if method == "resources/list":
        return _jsonrpc_ok(req_id, {"resources": get_ui_resources_metadata()}), None
    if method == "resources/templates/list":
        return _jsonrpc_ok(req_id, {"resourceTemplates": []}), None
    if method == "resources/read":
        return _handle_resources_read(req_id, params), None
    if method == "prompts/list":
        return _jsonrpc_ok(req_id, {"prompts": []}), None

    return _jsonrpc_err(req_id, -32601, f"Method not found: {method}"), None


def dispatch_payload(payload: Any) -> tuple[int, Any, str | None]:
    """Handle single JSON-RPC object or batch array. Returns (http_status, response_body_or_none, session_id)."""
    if isinstance(payload, list):
        if not payload:
            return 400, _jsonrpc_err(None, -32600, "Empty batch"), None
        responses = []
        session_id = None
        for item in payload:
            resp, sid = dispatch_single(item)
            if sid and not session_id:
                session_id = sid
            if resp is not None:
                responses.append(resp)
        if not responses:
            return 202, None, session_id
        return 200, responses, session_id

    resp, session_id = dispatch_single(payload)
    if resp is None:
        return 202, None, session_id
    return 200, resp, session_id
