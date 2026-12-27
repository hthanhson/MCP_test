"""Shared configuration and constants for ILVG MCP App Server."""

import os

SERVER_NAME = "ilvg-mcp-app-server"
SERVER_VERSION = "1.0.0"

MCP_PROTOCOL_VERSION = "2025-11-25"
SUPPORTED_MCP_VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")

MCP_APPS_EXTENSION_ID = "io.modelcontextprotocol/ui"
MCP_APPS_PROTOCOL_VERSION = "2026-01-26"
MCP_APPS_MIME_TYPE = "text/html;profile=mcp-app"

SDP_REQUEST_URL_TEMPLATE = (
    "https://sdpondemand.manageengine.com/app/itdesk/ui/requests/{id}/details"
)

# Request types from ILVG agent settings.mcs.yml
REQUEST_TYPE_LABELS = {
    1: "Chỉnh sửa thông tin cá nhân (gửi mail cho requester)",
    2: "Đăng ký nghỉ",
    3: "Công tác / đào tạo",
    4: "Thay đổi phân ca",
    5: "Sửa giờ vào - ra",
    6: "Đánh giá hợp đồng",
    7: "Nghỉ việc / chấm dứt HĐLĐ",
    8: "Phân ca bộ phận từ admin (Cần bạn xem)",
    9: "Bảng chấm công bộ phận (Cần bạn xem)",
    13: "Làm thêm giờ (OT)",
    14: "Điều chuyển (Cần bạn xem)",
    15: "Bổ nhiệm / miễn nhiệm (Cần bạn xem)",
    16: "Hoàn trả dịch vụ phúc lợi (Cần bạn xem)",
    17: "Thay ảnh đại diện",
    20: "Thanh toán BHXH (Cần bạn xem)",
    21: "Thay đổi thông tin đóng BHXH (Cần bạn xem)",
    22: "Yêu cầu hỗ trợ liên quan BH (Cần bạn xem)",
    23: "Quyết toán thuế (Cần bạn xem)",
    24: "Phân quyền SAP-HCM (Cần bạn xem)",
    25: "Quản lý hồ sơ bản mềm / upload hồ sơ (gửi mail cho requester)",
}

# Forbidden from calling Cap nhat trang thai yeu cau (quan tri)
NOTE_ONLY_REQUEST_TYPES = {1, 25}
MANUAL_REVIEW_REQUEST_TYPES = {8, 9, 14, 15, 16, 20, 21, 22, 23, 24}
FORBIDDEN_ADMIN_UPDATE_TYPES = NOTE_ONLY_REQUEST_TYPES | MANUAL_REVIEW_REQUEST_TYPES

PROCESS_STATUS_LABELS = {
    2: "Đã duyệt",
    4: "Đã hủy",
    6: "Không thành công",
}

FORM_TYPES = ("OFF", "NV", "LD", "360NF")
FORM_TYPE_LABELS = {
    "OFF": "Tắt / không đánh giá",
    "NV": "Nhân viên",
    "LD": "Lãnh đạo",
    "360NF": "Đánh giá 360",
}
ROLE_LABELS = {
    "nguoi_danh_gia": "Người đánh giá (QLTT)",
    "nguoi_phe_duyet": "Người phê duyệt (CBLĐ)",
    "nguoi_uy_quyen": "Người được ủy quyền",
}
REVIEW_STREAMS = (
    {"code": "0NF", "name": "0 Level"},
    {"code": "1NF", "name": "1 Level"},
    {"code": "2NF", "name": "2 Level"},
    {"code": "360NF", "name": "Đánh giá 360"},
    {"code": "360NF_WEIGHT", "name": "360 - Tỷ trọng"},
)

UI_URIS = {
    "ticket_queue": "ui://ilvg/ticket-queue.html",
    "permission_preview": "ui://ilvg/permission-preview.html",
    "request_action": "ui://ilvg/request-action.html",
    "review_builder": "ui://ilvg/review-builder.html",
    "status_dashboard": "ui://ilvg/status-dashboard.html",
    "mail_preview": "ui://ilvg/mail-preview.html",
    "close_ticket": "ui://ilvg/close-ticket.html",
}

DEFAULT_CSP = {
    "connectDomains": [],
    "resourceDomains": [],
    "frameDomains": [],
    "baseUriDomains": [],
}


def get_api_key() -> str:
    """Optional API key for protecting /mcp endpoint."""
    return os.environ.get("MCP_API_KEY", "").strip()


def get_allowed_origins() -> str:
    """CORS Access-Control-Allow-Origin value."""
    return os.environ.get("ALLOWED_ORIGINS", "*").strip() or "*"
