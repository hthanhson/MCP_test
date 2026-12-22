"""Vercel Python Serverless Function entrypoint reusing server.MCPRequestHandler."""

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from server import MCPRequestHandler  # noqa: E402


class handler(MCPRequestHandler):  # noqa: N801
    """Vercel expects a BaseHTTPRequestHandler subclass named `handler`."""
