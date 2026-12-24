# ILVG Custom UI MCP App Server

MCP Server chuẩn Streamable HTTP (`mcp-streamable-1.0`) triển khai đặc tả **MCP Apps** (`io.modelcontextprotocol/ui`, MIME type `text/html;profile=mcp-app`) cho **ILVG Agent** trên Microsoft Copilot và Copilot Studio preview chat.

## Giao diện cung cấp
| Tool | UI Resource URI | Chức năng |
|---|---|---|
| `ilvg_ticket_queue` | `ui://ilvg/ticket-queue.html` | Danh sách ticket SDP, 2 cột Trạng thái / Tình trạng ticket, phân trang JS + Xem tiếp, chọn nhiều xử lý lô |
| `ilvg_permission_preview` | `ui://ilvg/permission-preview.html` | Xem trước phân quyền QTNS UAT, độ tin cậy phê duyệt, chỉnh work log/mail, xác nhận |
| `ilvg_request_action_preview` | `ui://ilvg/request-action.html` | Hủy/cập nhật yêu cầu ILVG hoặc mở khóa công (gom nhóm theo ticket, nhân viên, giải trình từ/đến), chặn loại cấm |
| `ilvg_review_builder` | `ui://ilvg/review-builder.html` | Tạo/sửa kỳ, biểu mẫu (tự kiểm tra 100%, không hiện JSON) và đổi người đánh giá pool có bảng Hiện tại → Mới |
| `ilvg_mail_preview` | `ui://ilvg/mail-preview.html` | Xem, sửa tiêu đề/nội dung, chọn và xác nhận gửi mail cho requester |
| `ilvg_close_ticket` | `ui://ilvg/close-ticket.html` | Bảng 7 cột tách Trạng thái ticket / Xử lý, cột Thao tác gồm 2 icon Sửa kết quả & Mail (popover gửi mail riêng) và đóng hàng loạt |
| `ilvg_status_dashboard` | `ui://ilvg/status-dashboard.html` | Báo cáo kết quả xử lý (hỗ trợ `DA_GUI_MAIL` và xem lại `mailBody`) |

Tool nội bộ (`_meta.ui.visibility: ["app"]`): `ilvg_validate_request_action`, `ilvg_build_form_config`, `ilvg_list_templates`.

## Chạy nhanh (không cần cài package ngoài)
```powershell
python server.py --port 8765
```
- Preview Host tương tác: http://127.0.0.1:8765/preview
- MCP endpoint: http://127.0.0.1:8765/mcp
- Health check: http://127.0.0.1:8765/health

## Chạy test tự động
```powershell
python -m pytest -v
```

## Deploy & Kết nối Copilot Studio
Xem hướng dẫn đầy đủ tại [copilot-studio/SETUP_GUIDE.md](copilot-studio/SETUP_GUIDE.md).
