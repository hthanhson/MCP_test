"""Zero-dependency HTTP server for ILVG Custom UI MCP Apps (Streamable HTTP)."""

import argparse
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from mcp_core.config import (  # noqa: E402
    MCP_APPS_EXTENSION_ID,
    MCP_APPS_MIME_TYPE,
    MCP_PROTOCOL_VERSION,
    SERVER_NAME,
    SERVER_VERSION,
    get_allowed_origins,
)
from mcp_core.mock_data import MOCK_BY_TOOL  # noqa: E402
from mcp_core.protocol import dispatch_payload, is_authorized  # noqa: E402
from mcp_core.tools import TOOL_DEFS, get_ui_resources_metadata  # noqa: E402
from ui.preview_host import render_preview_host  # noqa: E402


def _send_cors(handler: BaseHTTPRequestHandler) -> None:
    handler.send_header("Access-Control-Allow-Origin", get_allowed_origins())
    handler.send_header("Access-Control-Allow-Methods", "POST, GET, DELETE, OPTIONS")
    handler.send_header(
        "Access-Control-Allow-Headers",
        "Content-Type, Accept, Authorization, X-API-Key, Mcp-Session-Id, Mcp-Protocol-Version",
    )
    handler.send_header("Access-Control-Expose-Headers", "Mcp-Session-Id, Mcp-Protocol-Version")


def _send_json(
    handler: BaseHTTPRequestHandler,
    status: int,
    data: object,
    extra_headers: dict[str, str] | None = None,
) -> None:
    raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(raw)))
    _send_cors(handler)
    if extra_headers:
        for k, v in extra_headers.items():
            handler.send_header(k, v)
    handler.end_headers()
    handler.wfile.write(raw)


def _send_html(handler: BaseHTTPRequestHandler, status: int, html: str) -> None:
    raw = html.encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "text/html; charset=utf-8")
    handler.send_header("Content-Length", str(len(raw)))
    handler.send_header("Cache-Control", "no-store")
    _send_cors(handler)
    handler.end_headers()
    handler.wfile.write(raw)


class MCPRequestHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args: object) -> None:
        sys.stderr.write(f"[{self.log_date_time_string()}] {format % args}\n")

    def do_OPTIONS(self) -> None:  # noqa: N802
        self.send_response(204)
        _send_cors(self)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _resolve_path(self) -> tuple[str, dict[str, list[str]]]:
        parsed = urlparse(self.path)
        qs = parse_qs(parsed.query)
        route_override = (qs.get("__route") or [""])[0].strip()
        raw_path = route_override or parsed.path
        return (raw_path.rstrip("/") or "/"), qs

    def do_GET(self) -> None:  # noqa: N802
        path, qs = self._resolve_path()

        if path == "/health":
            _send_json(
                self,
                200,
                {
                    "status": "ok",
                    "server": SERVER_NAME,
                    "version": SERVER_VERSION,
                    "mcpProtocolVersion": MCP_PROTOCOL_VERSION,
                    "extension": MCP_APPS_EXTENSION_ID,
                    "mimeType": MCP_APPS_MIME_TYPE,
                    "toolsCount": len(TOOL_DEFS),
                    "uiResourcesCount": len(get_ui_resources_metadata()),
                },
            )
            return

        if path == "/mock-args":
            tool = (qs.get("tool") or [""])[0]
            _send_json(self, 200, MOCK_BY_TOOL.get(tool, {}))
            return

        if path in ("/", "/preview"):
            _send_html(self, 200, render_preview_host())
            return

        if path in ("/mcp", "/api/mcp"):
            self.send_response(405)
            self.send_header("Allow", "POST, DELETE, OPTIONS")
            self.send_header("Content-Length", "0")
            _send_cors(self)
            self.end_headers()
            return

        _send_json(self, 404, {"error": "Not found", "path": path})

    def do_DELETE(self) -> None:  # noqa: N802
        path, _ = self._resolve_path()
        if path in ("/mcp", "/api/mcp"):
            if not is_authorized(dict(self.headers.items())):
                _send_json(self, 401, {"error": "Unauthorized"})
                return
            self.send_response(204)
            _send_cors(self)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        _send_json(self, 404, {"error": "Not found"})

    def do_POST(self) -> None:  # noqa: N802
        path, _ = self._resolve_path()
        if path not in ("/mcp", "/api/mcp"):
            _send_json(self, 404, {"error": "Not found", "path": path})
            return

        if not is_authorized(dict(self.headers.items())):
            _send_json(
                self,
                401,
                {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32001, "message": "Unauthorized: invalid or missing API key"},
                },
            )
            return

        content_len_str = self.headers.get("Content-Length", "0")
        try:
            content_len = int(content_len_str)
        except ValueError:
            content_len = 0
        if content_len > 2 * 1024 * 1024:
            _send_json(
                self,
                413,
                {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Payload too large"}},
            )
            return

        raw = self.rfile.read(content_len) if content_len > 0 else b""
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            _send_json(
                self,
                400,
                {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32700, "message": f"Parse error: {exc}"},
                },
            )
            return

        status, resp_body, new_session_id = dispatch_payload(payload)
        extra: dict[str, str] = {"Mcp-Protocol-Version": MCP_PROTOCOL_VERSION}
        incoming_sid = self.headers.get("Mcp-Session-Id", "").strip()
        if new_session_id:
            extra["Mcp-Session-Id"] = new_session_id
        elif incoming_sid:
            extra["Mcp-Session-Id"] = incoming_sid

        if status == 202 or resp_body is None:
            self.send_response(202)
            self.send_header("Content-Length", "0")
            _send_cors(self)
            for k, v in extra.items():
                self.send_header(k, v)
            self.end_headers()
            return

        _send_json(self, status, resp_body, extra_headers=extra)


def create_server(host: str = "127.0.0.1", port: int = 8765) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), MCPRequestHandler)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run ILVG Custom UI MCP App Server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()

    httpd = create_server(args.host, args.port)
    print(f"ILVG MCP App Server listening on http://{args.host}:{args.port}")
    print(f"  MCP endpoint : http://{args.host}:{args.port}/mcp")
    print(f"  Mock Host UI : http://{args.host}:{args.port}/preview")
    print(f"  Health check : http://{args.host}:{args.port}/health")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping server...")
    finally:
        httpd.server_close()


if __name__ == "__main__":
    main()
