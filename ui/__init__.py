"""HTML MCP App resources package (mimeType: text/html;profile=mcp-app)."""

from mcp_core.config import UI_URIS

from .mail_preview import render_mail_preview
from .close_ticket import render_close_ticket
from .permission_preview import render_permission_preview
from .request_action import render_request_action
from .review_builder import render_review_builder
from .status_dashboard import render_status_dashboard
from .ticket_queue import render_ticket_queue

_RENDERERS = {
    UI_URIS["ticket_queue"]: render_ticket_queue,
    UI_URIS["permission_preview"]: render_permission_preview,
    UI_URIS["request_action"]: render_request_action,
    UI_URIS["review_builder"]: render_review_builder,
    UI_URIS["status_dashboard"]: render_status_dashboard,
    UI_URIS["mail_preview"]: render_mail_preview,
    UI_URIS["close_ticket"]: render_close_ticket,
}


def render_ui_resource(uri: str) -> str | None:
    fn = _RENDERERS.get(uri)
    return fn() if fn else None
