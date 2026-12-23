"""MCP tool definitions and handlers for ILVG Agent Custom UIs."""

import json
from typing import Any, Callable

from .config import (
    DEFAULT_CSP,
    MCP_APPS_MIME_TYPE,
    REQUEST_TYPE_LABELS,
    REVIEW_STREAMS,
    SDP_REQUEST_URL_TEMPLATE,
    UI_URIS,
)
from .validators import build_form_config, validate_request_action


def _text_result(text: str, structured: dict[str, Any], is_error: bool = False) -> dict[str, Any]:
    return {
        "content": [{"type": "text", "text": text}],
        "structuredContent": structured,
        "isError": is_error,
    }


def _handle_ticket_queue(args: dict[str, Any]) -> dict[str, Any]:
    tickets = args.get("tickets")
    if not isinstance(tickets, list):
        tickets = []
    page_size = max(1, int(args.get("pageSize") or 15))
    max_visible = int(args.get("maxVisible") or 15)
    raw_total_count = args.get("totalCount")
    total_count = int(raw_total_count) if raw_total_count not in (None, "") else None
    has_more = bool(args.get("hasMore", False))
    title = str(args.get("title") or "Danh sách ticket ILVG đang mở").strip()

    # Only exclude closed/resolved/canceled tickets when processStatus is CHUA_XU_LY or blank
    excluded = {"closed", "resolved", "canceled", "cancelled"}
    valid_process_statuses = {"CHUA_XU_LY", "CHO_XAC_NHAN", "DA_XU_LY", "CAN_BAN_XEM", "LOI"}
    kept: list[dict[str, Any]] = []
    for t in tickets:
        if not isinstance(t, dict):
            continue
        p_status = str(t.get("processStatus") or "CHUA_XU_LY").strip().upper()
        if p_status not in valid_process_statuses:
            p_status = "CHUA_XU_LY"
        sdp_status = str(t.get("status") or "").strip().lower()
        if sdp_status in excluded and p_status == "CHUA_XU_LY":
            continue
        item = dict(t)
        item["processStatus"] = p_status
        kept.append(item)

    # Keep existing sort order (urgent first, then dueBy); do NOT push processed rows to bottom
    kept.sort(
        key=lambda t: (
            0 if (t.get("isOverdue") or t.get("isMajorIncident")) else 1,
            str(t.get("dueBy") or "9999"),
        )
    )

    total_active = sum(
        1 for t in kept if str(t.get("status") or "").strip().lower() not in excluded
    )
    processed_count = sum(1 for t in kept if t.get("processStatus") == "DA_XU_LY")
    overdue_count = sum(
        1
        for t in kept
        if (t.get("isOverdue") or t.get("isMajorIncident"))
        and str(t.get("status") or "").strip().lower() not in excluded
    )
    shown = kept[:page_size]
    remaining = max(0, len(kept) - len(shown))

    system_error = str(args.get("systemError") or "").strip()
    lines = [
        f"{title}: {total_active} ticket đang mở ({overdue_count} gấp/quá hạn), đã xử lý {processed_count}/{len(kept)}."
    ]
    if total_count is not None:
        lines.append(f"Tổng ticket trên hệ thống: {total_count}.")
    if system_error:
        lines.append(f"Lỗi: {system_error}")
    for t in shown[:5]:
        code = t.get("code") or t.get("id") or "?"
        subj = str(t.get("subject") or "")[:60]
        st = t.get("status") or ""
        ps = t.get("processStatus") or "CHUA_XU_LY"
        lines.append(f"- #{code}: {subj} ({st} · {ps})")
    if remaining > 0:
        lines.append(f"(còn {remaining} ticket ở trang sau)")

    structured: dict[str, Any] = {
        "title": title,
        "maxVisible": max_visible,
        "pageSize": page_size,
        "hasMore": has_more,
        "totalActive": total_active,
        "processedCount": processed_count,
        "overdueCount": overdue_count,
        "remainingCount": remaining,
        "sdpBaseUrl": SDP_REQUEST_URL_TEMPLATE,
        "systemError": system_error,
        "tickets": kept,
    }
    if total_count is not None:
        structured["totalCount"] = total_count
    return _text_result("\n".join(lines), structured)


def _handle_permission_preview(args: dict[str, Any]) -> dict[str, Any]:
    tickets = args.get("tickets")
    if not isinstance(tickets, list):
        tickets = []
    system_error = str(args.get("systemError") or "").strip()

    label_map = {
        "SE_GAN": "Sẽ gán",
        "KHONG_CAN_CAP": "Không cần cấp",
        "CAN_BO_SUNG": "Chưa đủ phê duyệt",
        "CAN_BAN_XEM": "Cần bạn xem",
        "LOI": "Lỗi",
    }
    lines = ["Bản xem trước phân quyền QTNS UAT:"]
    if system_error:
        lines.append(f"Lỗi: {system_error}")
    for tk in tickets:
        code = tk.get("ticketCode") or "?"
        dec = label_map.get(str(tk.get("decision") or ""), str(tk.get("decision") or ""))
        count = len(tk.get("items") or [])
        lines.append(f"- Ticket #{code}: {dec} ({count} mục)")
    if tickets:
        lines.append("Vui lòng kiểm tra và xác nhận trên thẻ UI trước khi thực hiện.")

    mail_targets = args.get("mailTargets") if isinstance(args.get("mailTargets"), list) else []
    structured = {
        "sdpBaseUrl": SDP_REQUEST_URL_TEMPLATE,
        "systemError": system_error,
        "tickets": tickets,
        "mailTargets": mail_targets,
    }
    return _text_result("\n".join(lines), structured)


def _handle_request_action_preview(args: dict[str, Any]) -> dict[str, Any]:
    mode = str(args.get("mode") or "cap_nhat_yeu_cau").strip()
    ticket_code = str(args.get("ticketCode") or "").strip()
    ticket_id = str(args.get("ticketId") or "").strip()
    summary = str(args.get("summary") or "").strip()
    system_error = str(args.get("systemError") or "").strip()
    requests = args.get("requests")
    if not isinstance(requests, list):
        requests = []

    validation = validate_request_action({"mode": mode, "requests": requests})
    action_title = "Mở khóa giải trình công ILVG" if mode == "mo_khoa_cong" else "Cập nhật / Hủy yêu cầu ILVG"
    lines = [f"{action_title}" + (f" - Ticket #{ticket_code}" if ticket_code else "")]
    if system_error:
        lines.append(f"Lỗi: {system_error}")
    if summary:
        lines.append(f"Yêu cầu: {summary}")
    lines.append(f"Số đơn: {len(requests)}. Trạng thái kiểm tra: {'Hợp lệ' if validation['valid'] else 'Cần bổ sung/kiểm tra'}.")
    for err in validation["errors"]:
        lines.append(f"- Lưu ý chặn: {err}")

    mail_targets = args.get("mailTargets") if isinstance(args.get("mailTargets"), list) else []
    structured = {
        "mode": mode,
        "ticketCode": ticket_code,
        "ticketId": ticket_id,
        "summary": summary,
        "sdpBaseUrl": SDP_REQUEST_URL_TEMPLATE,
        "systemError": system_error,
        "requests": requests,
        "requestTypeLabels": {str(k): v for k, v in REQUEST_TYPE_LABELS.items()},
        "validation": validation,
        "mailTargets": mail_targets,
    }
    return _text_result("\n".join(lines), structured)


def _handle_review_builder(args: dict[str, Any]) -> dict[str, Any]:
    mode = str(args.get("mode") or "create_form").strip()
    ticket_code = str(args.get("ticketCode") or "").strip()
    ticket_id = str(args.get("ticketId") or "").strip()
    system_error = str(args.get("systemError") or "").strip()
    prefill = args.get("prefill") if isinstance(args.get("prefill"), dict) else {}
    current = args.get("current") if isinstance(args.get("current"), dict) else {}
    check_phases = args.get("checkPhases") if isinstance(args.get("checkPhases"), list) else []
    org_units = args.get("orgUnits") if isinstance(args.get("orgUnits"), list) else []
    review_streams = (
        args.get("reviewStreams")
        if isinstance(args.get("reviewStreams"), list) and args.get("reviewStreams")
        else list(REVIEW_STREAMS)
    )
    warnings = args.get("warnings") if isinstance(args.get("warnings"), list) else []

    mode_labels = {
        "create_phase": "Tạo kỳ đánh giá QTNS",
        "create_form": "Tạo biểu mẫu đánh giá QTNS",
        "edit_phase": "Sửa kỳ đánh giá QTNS",
        "edit_form": "Sửa biểu mẫu đánh giá QTNS",
        "switch_pool": "Đổi người đánh giá trong pool KPI",
    }
    title = mode_labels.get(mode, "Quản lý đánh giá QTNS")
    lines = [title + (f" - Ticket #{ticket_code}" if ticket_code else "")]
    if system_error:
        lines.append(f"Lỗi: {system_error}")
    if prefill.get("name"):
        lines.append(f"Đối tượng: {prefill['name']}")
    lines.append("Mở biểu mẫu tương tác để kiểm tra, chỉnh sửa và xác nhận trước khi thực hiện.")

    mail_targets = args.get("mailTargets") if isinstance(args.get("mailTargets"), list) else []
    structured = {
        "mode": mode,
        "ticketCode": ticket_code,
        "ticketId": ticket_id,
        "sdpBaseUrl": SDP_REQUEST_URL_TEMPLATE,
        "systemError": system_error,
        "prefill": prefill,
        "current": current,
        "checkPhases": check_phases,
        "orgUnits": org_units,
        "reviewStreams": review_streams,
        "warnings": warnings,
        "mailTargets": mail_targets,
    }
    return _text_result("\n".join(lines), structured)


def _handle_status_dashboard(args: dict[str, Any]) -> dict[str, Any]:
    title = str(args.get("title") or "Kết quả xử lý ILVG").strip()
    summary = str(args.get("summary") or "").strip()
    system_error = str(args.get("systemError") or "").strip()
    results = args.get("results")
    if not isinstance(results, list):
        results = []

    ok_statuses = {"DA_GAN", "DA_HUY", "DA_MO_KHOA", "DA_CAP_NHAT", "DA_TAO", "KHONG_CAN_CAP"}
    ok_count = sum(1 for r in results if str(r.get("status") or "") in ok_statuses)
    mail_count = sum(1 for r in results if str(r.get("status") or "") in {"DA_GUI_MAIL", "DA_GHI_NOTE"})
    review_count = sum(1 for r in results if str(r.get("status") or "") == "CAN_BAN_XEM")
    err_count = sum(1 for r in results if str(r.get("status") or "") == "LOI")

    lines = [f"{title}: {ok_count} thành công, {mail_count} đã gửi mail, {review_count} cần bạn xem, {err_count} lỗi."]
    if system_error:
        lines.append(f"Lỗi: {system_error}")
    if summary:
        lines.append(summary)

    structured = {
        "title": title,
        "summary": summary,
        "sdpBaseUrl": SDP_REQUEST_URL_TEMPLATE,
        "systemError": system_error,
        "counts": {
            "total": len(results),
            "success": ok_count,
            "mail": mail_count,
            "note": mail_count,
            "review": review_count,
            "error": err_count,
        },
        "results": results,
    }
    return _text_result("\n".join(lines), structured)


def _handle_mail_preview(args: dict[str, Any]) -> dict[str, Any]:
    title = str(args.get("title") or "Mail chờ gửi cho requester").strip()
    mails = args.get("mails")
    if not isinstance(mails, list):
        mails = []
    system_error = str(args.get("systemError") or "").strip()

    lines = [f"{title}: {len(mails)} mail chờ gửi."]
    if system_error:
        lines.append(f"Lỗi: {system_error}")
    for m in mails:
        if not isinstance(m, dict):
            continue
        code = str(m.get("ticketCode") or "?").lstrip("#")
        subj = str(m.get("subject") or "").strip()
        body = str(m.get("body") or "")
        lines.append(f"- #{code}" + (f" ({subj})" if subj else "") + f":\n{body}")

    structured = {
        "title": title,
        "sdpBaseUrl": SDP_REQUEST_URL_TEMPLATE,
        "mails": mails,
        "systemError": system_error,
    }
    return _text_result("\n".join(lines), structured)


def _handle_validate_request_action(args: dict[str, Any]) -> dict[str, Any]:
    res = validate_request_action(args)
    msg = (
        "Dữ liệu hợp lệ, sẵn sàng xác nhận."
        if res["valid"]
        else f"Có {len(res['errors'])} lỗi cần sửa trước khi xác nhận."
    )
    return _text_result(msg, res)


def _handle_build_form_config(args: dict[str, Any]) -> dict[str, Any]:
    res = build_form_config(args)
    if res["valid"]:
        msg = "Cấu hình hợp lệ. Bạn có thể xác nhận tạo / cập nhật."
    else:
        msg = f"Có {len(res['errors'])} lỗi cần kiểm tra lại."
    return _text_result(msg, res)


def _handle_list_templates(_args: dict[str, Any]) -> dict[str, Any]:
    templates = [
        {"tool": "ilvg_ticket_queue", "uri": UI_URIS["ticket_queue"], "label": "Danh sách & chọn nhiều ticket SDP"},
        {"tool": "ilvg_permission_preview", "uri": UI_URIS["permission_preview"], "label": "Xem trước & xác nhận phân quyền QTNS"},
        {"tool": "ilvg_request_action_preview", "uri": UI_URIS["request_action"], "label": "Xử lý đơn ILVG & mở khóa công"},
        {"tool": "ilvg_review_builder", "uri": UI_URIS["review_builder"], "label": "Kỳ đánh giá, Biểu mẫu & Pool KPI"},
        {"tool": "ilvg_mail_preview", "uri": UI_URIS["mail_preview"], "label": "Xem, sửa, chọn & gửi mail requester"},
        {"tool": "ilvg_status_dashboard", "uri": UI_URIS["status_dashboard"], "label": "Báo cáo kết quả xử lý"},
    ]
    return _text_result(
        f"Có {len(templates)} giao diện MCP App cho ILVG Agent.",
        {"templates": templates, "mimeType": MCP_APPS_MIME_TYPE},
    )


TOOL_REGISTRY: list[tuple[dict[str, Any], Callable[[dict[str, Any]], dict[str, Any]]]] = [
    (
        {
            "name": "ilvg_ticket_queue",
            "title": "Danh sách ticket ILVG",
            "description": (
                "Hiển thị giao diện tương tác danh sách ticket ILVG đang mở từ SDP, tự động sắp xếp ticket gấp/quá hạn "
                "lên đầu, lọc/tìm kiếm, mở link SDP và cho phép technician chọn nhiều ticket để xử lý hàng loạt."
            ),
            "inputSchema": {
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "Tiêu đề hiển thị trên thẻ."},
                    "maxVisible": {"type": "integer", "default": 15, "description": "Giữ tương thích cũ; phân trang dùng pageSize."},
                    "pageSize": {"type": "integer", "default": 15, "description": "Số dòng mỗi trang."},
                    "totalCount": {"type": "integer", "description": "Tổng ticket thật, kể cả phần chưa tải."},
                    "hasMore": {"type": "boolean", "default": False, "description": "Còn ticket chưa tải."},
                    "systemError": {"type": "string", "description": "Thông báo lỗi hệ thống (vd 401/CSRF/lỗi kết nối). Dù có lỗi vẫn gọi UI; UI hiển thị icon cảnh báo và hiện lỗi khi rê chuột."},
                    "tickets": {
                        "type": "array",
                        "description": "Danh sách ticket ILVG lấy từ ME Bot BO / SDP.",
                        "items": {
                            "type": "object",
                            "properties": {
                                "id": {"type": "string", "description": "ID dài của ticket trên SDP."},
                                "code": {"type": "string", "description": "Mã ticket ngắn (vd \"901241\"), không kèm dấu #."},
                                "subject": {"type": "string"},
                                "description": {"type": "string", "description": "Mô tả ngắn tối đa ~80 ký tự."},
                                "status": {"type": "string", "description": "Trạng thái thật trên SDP (Open, In Progress, On Hold, Resolved...)."},
                                "processStatus": {
                                    "type": "string",
                                    "enum": ["CHUA_XU_LY", "CHO_XAC_NHAN", "DA_XU_LY", "CAN_BAN_XEM", "LOI"],
                                    "default": "CHUA_XU_LY",
                                    "description": "Trạng thái agent đã xử lý ticket này hay chưa.",
                                },
                                "processDetail": {"type": "string", "description": "Kết quả hoặc việc technician cần làm, một câu ngắn."},
                                "priority": {"type": "string"},
                                "dueBy": {"type": "string"},
                                "category": {"type": "string"},
                                "isOverdue": {"type": "boolean"},
                                "isMajorIncident": {"type": "boolean"},
                                "requesterName": {"type": "string"},
                                "requesterEmail": {"type": "string", "description": "Email requester, chỉ để hiển thị khi gửi mail. Không có thì bỏ trống."},
                                "technicianName": {"type": "string"},
                            },
                            "required": ["code", "subject", "status"],
                        },
                    },
                },
            },
            "_meta": {
                "ui": {
                    "resourceUri": UI_URIS["ticket_queue"],
                    "visibility": ["model", "app"],
                }
            },
        },
        _handle_ticket_queue,
    ),
    (
        {
            "name": "ilvg_permission_preview",
            "title": "Xem trước phân quyền QTNS",
            "description": (
                "Hiển thị bảng xem trước & xác nhận phân quyền QTNS UAT (một hoặc nhiều ticket), gồm kết quả thẩm định "
                "phê duyệt, độ tin cậy, kế hoạch xử lý (số phút work log, gửi mail requester) và nút Xác nhận/Hủy."
            ),
            "inputSchema": {
                "type": "object",
                "required": ["tickets"],
                "properties": {
                    "systemError": {"type": "string", "description": "Thông báo lỗi hệ thống (vd hết hạn Cookie 401, sai CSRF 403). Dù có lỗi vẫn gọi UI; UI hiển thị icon cảnh báo và hiện lỗi khi rê chuột."},
                    "mailTargets": {
                        "type": "array",
                        "description": "Requester của từng ticket trên màn, để hiển thị ở màn gửi mail.",
                        "items": {
                            "type": "object",
                            "required": ["ticketCode"],
                            "properties": {
                                "ticketCode": {"type": "string", "description": "Mã ticket ngắn, không có dấu #."},
                                "requesterName": {"type": "string"},
                                "requesterEmail": {"type": "string"},
                            },
                        },
                    },
                    "tickets": {
                        "type": "array",
                        "description": "Danh sách ticket phân quyền cần technician xem trước và xác nhận.",
                        "items": {
                            "type": "object",
                            "properties": {
                                "ticketCode": {"type": "string"},
                                "ticketId": {"type": "string"},
                                "decision": {
                                    "type": "string",
                                    "enum": ["SE_GAN", "KHONG_CAN_CAP", "CAN_BO_SUNG", "CAN_BAN_XEM", "LOI"],
                                },
                                "worklogMinutes": {"type": "integer", "default": 10},
                                "sendEmail": {"type": "boolean", "default": True},
                                "items": {
                                    "type": "array",
                                    "items": {
                                        "type": "object",
                                        "properties": {
                                            "employeeName": {"type": "string"},
                                            "employeeId": {"type": "string"},
                                            "email": {"type": "string"},
                                            "title": {"type": "string"},
                                            "company": {"type": "string"},
                                            "roleName": {"type": "string"},
                                            "roleId": {"type": "string", "description": "ID nhóm quyền (chuỗi số, vd \"104\")."},
                                            "orgName": {"type": "string"},
                                            "orgId": {"type": "string"},
                                            "approverName": {"type": "string"},
                                            "approverLevel": {"type": "string"},
                                            "approvalResult": {
                                                "type": "string",
                                                "enum": ["DAT", "DAT_MOT_PHAN", "KHONG_DAT"],
                                            },
                                            "confidence": {"type": "number"},
                                            "reason": {"type": "string"},
                                            "suggestedApprover": {"type": "string"},
                                            "minLevel": {"type": "string"},
                                            "plan": {"type": "array", "items": {"type": "string"}},
                                            "notes": {"type": "array", "items": {"type": "string"}},
                                            "isLowTrust": {"type": "boolean"},
                                        },
                                    },
                                },
                            },
                            "required": ["ticketCode", "decision", "items"],
                        },
                    }
                },
            },
            "_meta": {
                "ui": {
                    "resourceUri": UI_URIS["permission_preview"],
                    "visibility": ["model", "app"],
                }
            },
        },
        _handle_permission_preview,
    ),
    (
        {
            "name": "ilvg_request_action_preview",
            "title": "Xử lý đơn ILVG / Mở khóa công",
            "description": (
                "Hiển thị giao diện xem trước & chỉnh sửa xác nhận cho thao tác hủy/cập nhật yêu cầu ILVG "
                "(requestTypeId, processStatusId, YYYYMMDD, HHMMSS) hoặc mở khóa giải trình công. Tự động chặn các loại "
                "đơn chỉ ghi note (1, 25) và loại cần xem thủ công (8, 9, 14–16, 20–24)."
            ),
            "inputSchema": {
                "type": "object",
                "required": ["mode", "requests"],
                "properties": {
                    "mode": {
                        "type": "string",
                        "enum": ["cap_nhat_yeu_cau", "mo_khoa_cong"],
                    },
                    "ticketCode": {"type": "string"},
                    "ticketId": {"type": "string"},
                    "summary": {"type": "string", "description": "Tóm tắt dạng: <hành động> · <đối tượng> · <lý do>"},
                    "systemError": {"type": "string", "description": "Thông báo lỗi hệ thống (vd hết hạn Cookie 401, sai CSRF 403). Dù có lỗi vẫn gọi UI; UI hiển thị icon cảnh báo và hiện lỗi khi rê chuột."},
                    "mailTargets": {
                        "type": "array",
                        "description": "Requester của từng ticket trên màn, để hiển thị ở màn gửi mail.",
                        "items": {
                            "type": "object",
                            "required": ["ticketCode"],
                            "properties": {
                                "ticketCode": {"type": "string", "description": "Mã ticket ngắn, không có dấu #."},
                                "requesterName": {"type": "string"},
                                "requesterEmail": {"type": "string"},
                            },
                        },
                    },
                    "requests": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "requestId": {"type": "string"},
                                "ticketCode": {"type": "string", "description": "Mã ticket ngắn mà đơn thuộc về (không kèm #), dùng khi gộp nhiều ticket."},
                                "ticketId": {"type": "string", "description": "ID dài ticket trên SDP."},
                                "employeeName": {"type": "string", "description": "Tên nhân viên của đơn."},
                                "explainFrom": {"type": "string", "description": "Giải trình từ (chỉ cho mo_khoa_cong)."},
                                "explainTo": {"type": "string", "description": "Giải trình đến (chỉ cho mo_khoa_cong)."},
                                "requestTypeId": {"type": "string", "description": "Mã loại đơn dạng chuỗi số (vd \"2\"), hoặc \"?\" nếu chưa rõ."},
                                "requestTypeName": {"type": "string"},
                                "action": {"type": "string"},
                                "currentStatus": {"type": "string"},
                                "newProcessStatusId": {"type": "string", "description": "Mã trạng thái mới dạng chuỗi số (vd \"4\" = Đã hủy, \"6\" = Không thành công), hoặc \"?\" nếu chưa rõ."},
                                "newStatusLabel": {"type": "string"},
                                "startDate": {"type": "string"},
                                "endDate": {"type": "string"},
                                "startTime": {"type": "string"},
                                "endTime": {"type": "string"},
                                "warning": {"type": "string"},
                            },
                            "required": ["requestId"],
                        },
                    },
                },
            },
            "_meta": {
                "ui": {
                    "resourceUri": UI_URIS["request_action"],
                    "visibility": ["model", "app"],
                }
            },
        },
        _handle_request_action_preview,
    ),
    (
        {
            "name": "ilvg_review_builder",
            "title": "Quản lý kỳ, biểu mẫu & pool đánh giá",
            "description": (
                "Hiển thị giao diện tạo/sửa kỳ đánh giá, biểu mẫu đánh giá (tự động tính tổng tỷ trọng = 100%, không bắt "
                "technician viết JSON) hoặc đổi người đánh giá trong pool KPI trên QTNS UAT."
            ),
            "inputSchema": {
                "type": "object",
                "required": ["mode"],
                "properties": {
                    "mode": {
                        "type": "string",
                        "enum": ["create_phase", "create_form", "edit_phase", "edit_form", "switch_pool"],
                    },
                    "ticketCode": {"type": "string"},
                    "ticketId": {"type": "string"},
                    "prefill": {"type": "object", "description": "Dữ liệu đã đọc từ ticket/chat để điền sẵn (edit_phase hỗ trợ orgIds, quarterStartDate, quarterEndDate; switch_pool hỗ trợ poolName, employeeName, newPersonName)."},
                    "current": {
                        "type": "object",
                        "description": "Giá trị hiện tại, lấy từ chi_tiet.hien_tai của bước xem_truoc.",
                        "properties": {
                            "name": {"type": "string"},
                            "description": {"type": "string"},
                            "startDate": {"type": "string"},
                            "endDate": {"type": "string"},
                            "status": {"type": "string", "enum": ["", "bat", "tat"]},
                            "orgIds": {"type": "string"},
                            "quarterStartDate": {"type": "string"},
                            "quarterEndDate": {"type": "string"},
                            "personId": {"type": "string"},
                            "personName": {"type": "string"},
                        },
                    },
                    "checkPhases": {"type": "array", "items": {"type": "object"}},
                    "orgUnits": {"type": "array", "items": {"type": "object"}},
                    "reviewStreams": {"type": "array", "items": {"type": "object"}},
                    "warnings": {"type": "array", "items": {"type": "string"}},
                    "systemError": {"type": "string", "description": "Thông báo lỗi hệ thống (vd hết hạn Cookie 401, sai CSRF 403). Dù có lỗi vẫn gọi UI; UI hiển thị icon cảnh báo và hiện lỗi khi rê chuột."},
                    "mailTargets": {
                        "type": "array",
                        "description": "Requester của từng ticket trên màn, để hiển thị ở màn gửi mail.",
                        "items": {
                            "type": "object",
                            "required": ["ticketCode"],
                            "properties": {
                                "ticketCode": {"type": "string", "description": "Mã ticket ngắn, không có dấu #."},
                                "requesterName": {"type": "string"},
                                "requesterEmail": {"type": "string"},
                            },
                        },
                    },
                },
            },
            "_meta": {
                "ui": {
                    "resourceUri": UI_URIS["review_builder"],
                    "visibility": ["model", "app"],
                }
            },
        },
        _handle_review_builder,
    ),
    (
        {
            "name": "ilvg_mail_preview",
            "title": "Xem & gửi mail requester",
            "description": (
                "Hiển thị màn xem, sửa tiêu đề/nội dung, chọn và xác nhận gửi mail cho requester "
                "(một hoặc nhiều ticket) trước khi ME Bot BO thực hiện gửi."
            ),
            "inputSchema": {
                "type": "object",
                "required": ["mails"],
                "properties": {
                    "title": {"type": "string", "default": "Mail chờ gửi cho requester"},
                    "mails": {
                        "type": "array",
                        "description": "Mỗi ticket một phần tử.",
                        "items": {
                            "type": "object",
                            "required": ["ticketCode", "body"],
                            "properties": {
                                "ticketCode": {"type": "string", "description": "Mã ticket ngắn, không có dấu #."},
                                "ticketId": {"type": "string", "description": "ID dài trên SDP, để mở link."},
                                "requesterName": {"type": "string", "description": "Chỉ để hiển thị."},
                                "requesterEmail": {"type": "string", "description": "Chỉ để hiển thị. Trống thì khóa ô chọn."},
                                "requestSummary": {"type": "string", "description": "Yêu cầu của requester, một câu."},
                                "templateName": {"type": "string", "description": "Tên mẫu mail."},
                                "subject": {"type": "string", "description": "Trống thì flow tự đặt tiêu đề Re: ..."},
                                "body": {"type": "string", "description": "Nguyên văn mail, chữ thường, xuống dòng bằng \\n."},
                                "notes": {
                                    "type": "array",
                                    "items": {"type": "string"},
                                    "description": "Lưu ý cho technician.",
                                },
                            },
                        },
                    },
                    "systemError": {"type": "string", "description": "Thông báo lỗi hệ thống (nếu có). Dù có lỗi vẫn mở UI."},
                },
            },
            "_meta": {
                "ui": {
                    "resourceUri": UI_URIS["mail_preview"],
                    "visibility": ["model", "app"],
                }
            },
        },
        _handle_mail_preview,
    ),
    (
        {
            "name": "ilvg_status_dashboard",
            "title": "Báo cáo kết quả xử lý ILVG",
            "description": (
                "Hiển thị bảng tổng hợp kết quả xử lý một hoặc nhiều ticket ILVG/QTNS với bộ lọc trạng thái, "
                "link mở nhanh SDP và tóm tắt nghiệp vụ dễ đọc."
            ),
            "inputSchema": {
                "type": "object",
                "required": ["results"],
                "properties": {
                    "title": {"type": "string"},
                    "summary": {"type": "string"},
                    "systemError": {"type": "string", "description": "Thông báo lỗi hệ thống (vd hết hạn Cookie 401, sai CSRF 403). Dù có lỗi vẫn gọi UI; UI hiển thị icon cảnh báo và hiện lỗi khi rê chuột."},
                    "results": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "ticketCode": {"type": "string"},
                                "ticketId": {"type": "string"},
                                "requestId": {"type": "string"},
                                "action": {"type": "string"},
                                "status": {
                                    "type": "string",
                                    "enum": [
                                        "DA_GAN",
                                        "DA_HUY",
                                        "DA_MO_KHOA",
                                        "DA_GUI_MAIL",
                                        "DA_GHI_NOTE",
                                        "DA_CAP_NHAT",
                                        "DA_TAO",
                                        "KHONG_CAN_CAP",
                                        "CAN_BAN_XEM",
                                        "LOI",
                                    ],
                                },
                                "detail": {"type": "string"},
                                "notes": {"type": "string"},
                                "mailBody": {"type": "string", "description": "Nội dung mail đã gửi (nếu có) để bấm xem lại."},
                            },
                            "required": ["ticketCode", "status", "detail"],
                        },
                    },
                },
            },
            "_meta": {
                "ui": {
                    "resourceUri": UI_URIS["status_dashboard"],
                    "visibility": ["model", "app"],
                }
            },
        },
        _handle_status_dashboard,
    ),
    # App-only helper tools (called from UI iframes via tools/call, hidden from LLM)
    (
        {
            "name": "ilvg_validate_request_action",
            "title": "Kiểm tra hợp lệ thao tác đơn ILVG",
            "description": "App-only: Kiểm tra loại đơn bị chặn, trạng thái và định dạng YYYYMMDD/HHMMSS.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "mode": {"type": "string"},
                    "requests": {"type": "array", "items": {"type": "object"}},
                },
            },
            "_meta": {"ui": {"visibility": ["app"]}},
        },
        _handle_validate_request_action,
    ),
    (
        {
            "name": "ilvg_build_form_config",
            "title": "Kiểm tra & dựng cấu hình biểu mẫu QTNS",
            "description": "App-only: Kiểm tra tổng tỷ trọng 100%, ngày hợp lệ và ghép formConfig JSON cho Tao bieu mau.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "mode": {"type": "string"},
                    "name": {"type": "string"},
                    "description": {"type": "string"},
                    "checkPhaseId": {"type": "string"},
                    "phaseStartDate": {"type": "string"},
                    "phaseEndDate": {"type": "string"},
                    "formType": {"type": "string"},
                    "reviewStreamCode": {"type": "string"},
                    "year": {"type": "string", "description": "Năm đánh giá dạng chuỗi số, vd \"2027\"."},
                    "startDate": {"type": "string"},
                    "endDate": {"type": "string"},
                    "quarterStartDate": {"type": "string", "description": "Ngày bắt đầu quý yyyy-MM-dd (cho edit_phase)."},
                    "quarterEndDate": {"type": "string", "description": "Ngày kết thúc quý yyyy-MM-dd (cho edit_phase)."},
                    "isQuarterly": {"type": "boolean"},
                    "orgIds": {"type": "string", "description": "ID đơn vị cấp 2 nối bằng dấu phẩy, vd \"45002501,45000010\"."},
                    "status": {"type": "string"},
                    "simpleConfigs": {"type": "array", "items": {"type": "object"}},
                    "groups": {"type": "array", "items": {"type": "object"}},
                    "poolId": {"type": "string"},
                    "employeeId": {"type": "string"},
                    "role": {"type": "string"},
                    "newPersonId": {"type": "string"},
                },
            },
            "_meta": {"ui": {"visibility": ["app"]}},
        },
        _handle_build_form_config,
    ),
    (
        {
            "name": "ilvg_list_templates",
            "title": "Liệt kê giao diện MCP App",
            "description": "App-only: Trả về danh sách các MCP App UI đang sẵn sàng trên server.",
            "inputSchema": {"type": "object", "properties": {}},
            "_meta": {"ui": {"visibility": ["app"]}},
        },
        _handle_list_templates,
    ),
]


TOOL_DEFS = [item[0] for item in TOOL_REGISTRY]
TOOL_HANDLERS = {item[0]["name"]: item[1] for item in TOOL_REGISTRY}


def get_ui_resources_metadata() -> list[dict[str, Any]]:
    meta_ui = {
        "csp": DEFAULT_CSP,
        "prefersBorder": True,
        "availableDisplayModes": ["inline", "fullscreen"],
        "preferredDisplayMode": "inline",
    }
    return [
        {
            "uri": UI_URIS["ticket_queue"],
            "name": "ilvg-ticket-queue",
            "title": "Danh sách ticket ILVG",
            "description": "Giao diện tương tác danh sách và chọn nhiều ticket SDP.",
            "mimeType": MCP_APPS_MIME_TYPE,
            "_meta": {"ui": meta_ui},
        },
        {
            "uri": UI_URIS["permission_preview"],
            "name": "ilvg-permission-preview",
            "title": "Xem trước phân quyền QTNS",
            "description": "Giao diện xem trước, kiểm tra độ tin cậy phê duyệt và xác nhận phân quyền QTNS UAT.",
            "mimeType": MCP_APPS_MIME_TYPE,
            "_meta": {"ui": meta_ui},
        },
        {
            "uri": UI_URIS["request_action"],
            "name": "ilvg-request-action",
            "title": "Xử lý đơn ILVG / Mở khóa công",
            "description": "Giao diện xem trước và xác nhận hủy/cập nhật yêu cầu ILVG hoặc mở khóa giải trình công.",
            "mimeType": MCP_APPS_MIME_TYPE,
            "_meta": {"ui": meta_ui},
        },
        {
            "uri": UI_URIS["review_builder"],
            "name": "ilvg-review-builder",
            "title": "Quản lý đánh giá QTNS",
            "description": "Giao diện tạo/sửa kỳ đánh giá, biểu mẫu (không cần viết JSON) và đổi người đánh giá pool.",
            "mimeType": MCP_APPS_MIME_TYPE,
            "_meta": {"ui": meta_ui},
        },
        {
            "uri": UI_URIS["mail_preview"],
            "name": "ilvg-mail-preview",
            "title": "Xem & gửi mail requester",
            "description": "Giao diện xem, sửa, chọn và xác nhận gửi mail cho requester.",
            "mimeType": MCP_APPS_MIME_TYPE,
            "_meta": {"ui": meta_ui},
        },
        {
            "uri": UI_URIS["status_dashboard"],
            "name": "ilvg-status-dashboard",
            "title": "Báo cáo kết quả ILVG",
            "description": "Bảng tổng hợp kết quả xử lý ticket ILVG và QTNS.",
            "mimeType": MCP_APPS_MIME_TYPE,
            "_meta": {"ui": meta_ui},
        },
    ]


def serialize_tool_meta_json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False)
