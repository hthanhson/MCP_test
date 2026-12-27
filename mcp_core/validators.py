"""Business validation and formConfig builder matching ILVG agent rules."""

import json
import re
from datetime import datetime
from typing import Any

from .config import (
    FORBIDDEN_ADMIN_UPDATE_TYPES,
    FORM_TYPES,
    FORM_TYPE_LABELS,
    MANUAL_REVIEW_REQUEST_TYPES,
    NOTE_ONLY_REQUEST_TYPES,
    PROCESS_STATUS_LABELS,
    REQUEST_TYPE_LABELS,
    REVIEW_STREAMS,
    ROLE_LABELS,
)

DIGITS_RE = re.compile(r"^\d+$")

DATE_ISO_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
DATE_COMPACT_RE = re.compile(r"^\d{8}$")
TIME_COMPACT_RE = re.compile(r"^\d{6}$")
VALID_STREAM_CODES = {s["code"] for s in REVIEW_STREAMS}
WEIGHT_TOLERANCE = 0.01


def _is_valid_date_iso(value: str) -> bool:
    if not DATE_ISO_RE.match(value):
        return False
    try:
        datetime.strptime(value, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def _is_valid_date_compact(value: str) -> bool:
    if not DATE_COMPACT_RE.match(value):
        return False
    try:
        datetime.strptime(value, "%Y%m%d")
        return True
    except ValueError:
        return False


def _is_valid_time_compact(value: str) -> bool:
    if not TIME_COMPACT_RE.match(value):
        return False
    try:
        datetime.strptime(value, "%H%M%S")
        return True
    except ValueError:
        return False


def _fmt_date_compact(value: str) -> str:
    if DATE_COMPACT_RE.match(value):
        return f"{value[6:8]}/{value[4:6]}/{value[0:4]}"
    return value


def _fmt_time_compact(value: str) -> str:
    if TIME_COMPACT_RE.match(value):
        return f"{value[0:2]}:{value[2:4]}"
    return value


def _fmt_date_iso(value: str) -> str:
    if DATE_ISO_RE.match(value):
        return f"{value[8:10]}/{value[5:7]}/{value[0:4]}"
    return value


def _named_or_id(name: Any, obj_id: Any) -> str:
    n = str(name or "").strip()
    c = str(obj_id or "").strip()
    if n:
        return n
    if c:
        return f"Chưa có tên (ID {c})"
    return ""


def _parse_int_field(value: Any) -> tuple[int | None, str]:
    """Convert numeric string/int to int while preserving '?' and blanks."""
    if value is None:
        return None, ""
    text = str(value).strip()
    if text == "" or text == "?":
        return None, text
    return int(text), text


def _parse_org_ids(org_ids: Any) -> list[str]:
    if isinstance(org_ids, str):
        return [o.strip() for o in org_ids.split(",") if o.strip()]
    if isinstance(org_ids, list):
        return [str(o).strip() for o in org_ids if str(o).strip()]
    return []


def _parse_float(value: Any) -> float | None:
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip().replace(",", ".")
    try:
        return float(text)
    except ValueError:
        return None


def _weight_str(value: Any) -> str:
    """Keep original numeric representation without unnecessary rounding."""
    if value is None:
        return "0"
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, int):
        return str(value)
    return format(value, "g") if abs(value) >= 1e12 else str(value)


def _bilingual_json(vi: str, en: str, shared_labels: list[str], label: str) -> str:
    vi_s = (vi or "").strip()
    en_s = (en or "").strip()
    if vi_s and not en_s:
        en_s = vi_s
        shared_labels.append(label)
    elif en_s and not vi_s:
        vi_s = en_s
        shared_labels.append(label)
    return json.dumps({"vi": vi_s, "en": en_s}, ensure_ascii=False, separators=(",", ":"))


def normalize_code_options(
    raw_options: Any,
    blocked_codes: set[int] | None = None,
) -> tuple[list[dict[str, str]], dict[int, str]]:
    """Sanitize optional [{code, label}] list keeping first-seen order.

    Returns:
      - selectable: entries with numeric code & non-empty label, deduped, excluding blocked_codes
      - label_map: int code -> label for all valid numeric entries (used strictly for naming)
    """
    selectable: list[dict[str, str]] = []
    label_map: dict[int, str] = {}
    if not isinstance(raw_options, list):
        return selectable, label_map
    seen: set[int] = set()
    for item in raw_options:
        if not isinstance(item, dict):
            continue
        raw_code = str(item.get("code") if item.get("code") is not None else "").strip()
        label = str(item.get("label") or "").strip()
        if not raw_code or not label or not DIGITS_RE.match(raw_code):
            continue
        code_int = int(raw_code)
        if code_int in seen:
            continue
        seen.add(code_int)
        code_str = str(code_int)
        label_map[code_int] = label
        if blocked_codes and code_int in blocked_codes:
            continue
        selectable.append({"code": code_str, "label": label})
    return selectable, label_map


def _resolve_label(
    code_int: int | None,
    custom_map: dict[int, str],
    row_label: Any,
    default_map: dict[int, str],
) -> str:
    """Resolve display name: agent options -> row label -> default map -> 'Chưa rõ'."""
    if code_int is not None and code_int in custom_map:
        return custom_map[code_int]
    row_lbl = str(row_label or "").strip()
    if row_lbl:
        return row_lbl
    if code_int is not None and code_int in default_map:
        return default_map[code_int]
    return "Chưa rõ"


def validate_request_action(payload: dict[str, Any]) -> dict[str, Any]:
    """Validate ILVG request update/cancel or attendance unlock rows."""
    mode = str(payload.get("mode") or "cap_nhat_yeu_cau").strip()
    rows = payload.get("requests") or []
    _, custom_status_map = normalize_code_options(payload.get("statusOptions"))
    _, custom_type_map = normalize_code_options(
        payload.get("requestTypeOptions"), blocked_codes=FORBIDDEN_ADMIN_UPDATE_TYPES
    )
    errors: list[str] = []
    warnings: list[str] = []
    normalized: list[dict[str, Any]] = []

    if not isinstance(rows, list) or not rows:
        return {
            "valid": False,
            "errors": ["Chưa có dòng yêu cầu nào để kiểm tra."],
            "warnings": [],
            "rows": [],
        }

    for idx, row in enumerate(rows, start=1):
        if not isinstance(row, dict):
            errors.append(f"Dòng {idx}: dữ liệu không hợp lệ.")
            continue
        req_id = str(row.get("requestId") or "").strip()
        if not req_id:
            errors.append(f"Dòng {idx}: thiếu mã yêu cầu.")

        if mode == "mo_khoa_cong":
            normalized.append(
                {
                    "requestId": req_id,
                    "action": "Mở khóa công",
                    "blocked": False,
                }
            )
            continue

        action = str(row.get("action") or "").strip()
        action_low = action.lower()
        is_cancel = action_low == "hủy"
        is_update = action_low == "cập nhật"
        blocked = False
        if not is_cancel and not is_update:
            blocked = True
            errors.append(
                f"Dòng {idx} ({req_id or '?'}): chưa rõ thao tác (chỉ hỗ trợ Hủy hoặc Cập nhật)."
            )

        raw_type = row.get("requestTypeId")
        type_id: int | None = None
        try:
            type_id, type_text = _parse_int_field(raw_type)
            if type_id is None:
                errors.append(f"Dòng {idx} ({req_id or '?'}): chưa chọn loại đơn.")
        except ValueError:
            errors.append(f"Dòng {idx} ({req_id}): loại đơn không hợp lệ.")

        resolved_type_name = _resolve_label(
            type_id, custom_type_map, row.get("requestTypeName"), REQUEST_TYPE_LABELS
        ) if type_id is not None else ""

        if type_id in NOTE_ONLY_REQUEST_TYPES:
            blocked = True
            errors.append(
                f"Dòng {idx} ({req_id}): loại đơn {resolved_type_name} KHÔNG được gọi thao tác quản trị — chỉ gửi mail cho requester."
            )
        elif type_id in MANUAL_REVIEW_REQUEST_TYPES:
            blocked = True
            errors.append(
                f"Dòng {idx} ({req_id}): loại đơn {resolved_type_name} KHÔNG được gọi thao tác quản trị — báo Cần bạn xem."
            )

        raw_status = row.get("newProcessStatusId")
        status_id: int | None = None
        try:
            parsed_status, status_text = _parse_int_field(raw_status)
            if is_cancel:
                status_id = 4 if parsed_status is None and status_text in ("", "?") else parsed_status
            elif is_update:
                status_id = parsed_status
                if status_id is None:
                    errors.append(f"Dòng {idx} ({req_id}): chưa chọn trạng thái mới.")
            else:
                status_id = parsed_status
        except ValueError:
            errors.append(f"Dòng {idx} ({req_id}): trạng thái mới không hợp lệ.")

        if is_cancel and status_id == 2:
            approved_label = _resolve_label(2, custom_status_map, row.get("newStatusLabel"), PROCESS_STATUS_LABELS)
            errors.append(
                f"Dòng {idx} ({req_id}): trạng thái {approved_label} chỉ chọn được khi thao tác là Cập nhật."
            )

        resolved_status_name = _resolve_label(
            status_id, custom_status_map, row.get("newStatusLabel"), PROCESS_STATUS_LABELS
        ) if status_id is not None else ""

        for field_key, label in (("startDate", "Ngày bắt đầu"), ("endDate", "Ngày kết thúc")):
            val = str(row.get(field_key) or "").strip()
            if val and not _is_valid_date_compact(val):
                errors.append(
                    f"Dòng {idx} ({req_id}): {label} '{_fmt_date_compact(val)}' phải đúng định dạng dd/MM/yyyy."
                )
        for field_key, label in (("startTime", "Giờ bắt đầu"), ("endTime", "Giờ kết thúc")):
            val = str(row.get(field_key) or "").strip()
            if val and not _is_valid_time_compact(val):
                errors.append(
                    f"Dòng {idx} ({req_id}): {label} '{_fmt_time_compact(val)}' phải đúng định dạng HH:mm."
                )

        sd = str(row.get("startDate") or "").strip()
        ed = str(row.get("endDate") or "").strip()
        if sd and ed and _is_valid_date_compact(sd) and _is_valid_date_compact(ed) and ed < sd:
            errors.append(f"Dòng {idx} ({req_id}): ngày kết thúc nhỏ hơn ngày bắt đầu.")

        cur_status = str(row.get("currentStatus") or "").strip().lower()
        if "đã phê duyệt" in cur_status or "cblđ đã duyệt" in cur_status:
            warnings.append(
                f"Dòng {idx} ({req_id}): đơn đã được CBLĐ phê duyệt — theo quy tắc chỉ ghi note HR xóa trên SAP, không hủy trực tiếp."
            )

        if type_id in (2, 3) and req_id and "." not in req_id:
            warnings.append(
                f"Dòng {idx} ({req_id}): đơn {resolved_type_name} thường có phần sau dấu chấm (vd 7949117.1). Kiểm tra lại mã đầy đủ."
            )

        normalized.append(
            {
                "requestId": req_id,
                "requestTypeId": type_id,
                "requestTypeName": resolved_type_name,
                "action": action,
                "newProcessStatusId": status_id,
                "newStatusLabel": resolved_status_name,
                "startDate": sd,
                "endDate": ed,
                "startTime": str(row.get("startTime") or "").strip(),
                "endTime": str(row.get("endTime") or "").strip(),
                "blocked": blocked,
            }
        )

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "rows": normalized,
    }


def normalize_string_code_options(
    raw_options: Any,
) -> tuple[list[dict[str, str]], dict[str, str]]:
    """Sanitize optional [{code, label}] list keeping first-seen order."""
    result: list[dict[str, str]] = []
    label_map: dict[str, str] = {}
    if not isinstance(raw_options, list):
        return result, label_map
    seen: set[str] = set()
    for item in raw_options:
        if not isinstance(item, dict):
            continue
        code = str(item.get("code") or "").strip()
        label = str(item.get("label") or "").strip()
        if not code or not label or code in seen:
            continue
        seen.add(code)
        result.append({"code": code, "label": label})
        label_map[code] = label
    return result, label_map


def normalize_stream_options(
    raw_streams: Any,
) -> tuple[list[dict[str, str]], dict[str, str]]:
    """Sanitize optional [{code, name}] reviewStreams list keeping first-seen order."""
    result: list[dict[str, str]] = []
    name_map: dict[str, str] = {}
    if not isinstance(raw_streams, list):
        return result, name_map
    seen: set[str] = set()
    for item in raw_streams:
        if not isinstance(item, dict):
            continue
        code = str(item.get("code") or "").strip()
        name = str(item.get("name") or "").strip()
        if not code or not name or code in seen:
            continue
        seen.add(code)
        result.append({"code": code, "name": name})
        name_map[code] = name
    return result, name_map


def _check_missing_orgs(org_ids: list[str], raw_org_units: Any, errors: list[str]) -> None:
    if not isinstance(raw_org_units, list) or not raw_org_units:
        return
    valid_ids = {
        str(o.get("organization_id") or "").strip()
        for o in raw_org_units
        if isinstance(o, dict) and str(o.get("organization_id") or "").strip()
    }
    if not valid_ids:
        return
    for oid in org_ids:
        if oid not in valid_ids:
            errors.append(f"Đơn vị (ID {oid}): Không có trong danh sách.")


def build_form_config(payload: dict[str, Any]) -> dict[str, Any]:
    """Validate review form / check phase payload and build exact QTNS formConfig JSON string."""
    mode = str(payload.get("mode") or "create_form").strip()
    errors: list[str] = []
    warnings: list[str] = []
    shared_labels: list[str] = []

    if mode == "switch_pool":
        pool_id = str(payload.get("poolId") or "").strip()
        emp_id = str(payload.get("employeeId") or "").strip()
        role = str(payload.get("role") or "").strip()
        new_person = str(payload.get("newPersonId") or "").strip()
        if not pool_id:
            errors.append("Thiếu thông tin pool đánh giá.")
        if not emp_id:
            errors.append("Thiếu nhân viên được đánh giá.")
        if role not in ROLE_LABELS:
            errors.append("Vai trò cần đổi không hợp lệ.")
        if role != "nguoi_uy_quyen" and not new_person:
            errors.append("Thiếu người đánh giá / phê duyệt mới.")
        pool_disp = _named_or_id(payload.get("poolName"), pool_id)
        emp_disp = _named_or_id(payload.get("employeeName"), emp_id)
        new_disp = _named_or_id(payload.get("newPersonName"), new_person)
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings,
            "summaryLines": [
                line for line in [
                    f"Pool: {pool_disp}" if pool_disp else "",
                    f"Nhân viên: {emp_disp}" if emp_disp else "",
                    f"Vai trò: {ROLE_LABELS.get(role, role)}" if role else "",
                    f"Người mới: {new_disp or 'Bỏ ủy quyền'}",
                ] if line
            ],
            "formConfig": "",
        }

    name = str(payload.get("name") or "").strip()
    start_date = str(payload.get("startDate") or "").strip()
    end_date = str(payload.get("endDate") or "").strip()

    if mode in ("create_phase", "create_form") and not name:
        errors.append("Chưa nhập tên.")
    if start_date and not _is_valid_date_iso(start_date):
        errors.append("Ngày bắt đầu phải đúng định dạng dd/MM/yyyy.")
    if end_date and not _is_valid_date_iso(end_date):
        errors.append("Ngày kết thúc phải đúng định dạng dd/MM/yyyy.")
    if mode in ("create_phase", "create_form"):
        if not start_date:
            errors.append("Thiếu ngày bắt đầu.")
        if not end_date:
            errors.append("Thiếu ngày kết thúc.")
    if start_date and end_date and _is_valid_date_iso(start_date) and _is_valid_date_iso(end_date):
        if end_date < start_date:
            errors.append("Ngày kết thúc không được nhỏ hơn ngày bắt đầu.")

    if mode in ("create_phase", "edit_phase", "edit_form"):
        summary_lines = [line for line in [
            f"Tên: {name}" if name else "",
            f"Thời gian: {_fmt_date_iso(start_date) or '-'} → {_fmt_date_iso(end_date) or '-'}",
        ] if line]
        if mode == "create_phase":
            org_ids = _parse_org_ids(payload.get("orgIds"))
            if not org_ids:
                errors.append("Chưa chọn đơn vị áp dụng.")
            else:
                _check_missing_orgs(org_ids, payload.get("orgUnits"), errors)
            summary_lines.append(f"Theo quý: {'Có' if payload.get('isQuarterly') else 'Không'}")
            summary_lines.append(f"Số đơn vị: {len(org_ids)}")
        if mode == "edit_phase":
            q_start = str(payload.get("quarterStartDate") or "").strip()
            q_end = str(payload.get("quarterEndDate") or "").strip()
            if q_start and not _is_valid_date_iso(q_start):
                errors.append("Ngày bắt đầu quý phải đúng định dạng dd/MM/yyyy.")
            if q_end and not _is_valid_date_iso(q_end):
                errors.append("Ngày kết thúc quý phải đúng định dạng dd/MM/yyyy.")
            if q_start and q_end and _is_valid_date_iso(q_start) and _is_valid_date_iso(q_end):
                if q_end < q_start:
                    errors.append("Ngày kết thúc quý không được nhỏ hơn ngày bắt đầu quý.")
            if q_start or q_end:
                summary_lines.append(f"Thời gian quý: {_fmt_date_iso(q_start) or '-'} → {_fmt_date_iso(q_end) or '-'}")
            org_ids_edit = _parse_org_ids(payload.get("orgIds"))
            if org_ids_edit:
                _check_missing_orgs(org_ids_edit, payload.get("orgUnits"), errors)
                summary_lines.append(f"Số đơn vị: {len(org_ids_edit)}")
        if mode in ("edit_phase", "edit_form") and str(payload.get("status") or "") == "tat":
            warnings.append("QTNS không có API xóa: thao tác sẽ TẮT đối tượng thay vì xóa.")
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings,
            "summaryLines": summary_lines,
            "formConfig": "",
        }

    # create_form validation & formConfig build
    check_phase_id = str(payload.get("checkPhaseId") or "").strip()
    form_type = str(payload.get("formType") or "").strip()
    stream_code = str(payload.get("reviewStreamCode") or "").strip()
    raw_year = payload.get("year")
    if raw_year not in (None, ""):
        try:
            year_val, _ = _parse_int_field(raw_year)
            if year_val is not None and (year_val < 2000 or year_val > 2100):
                errors.append(f"Năm đánh giá '{raw_year}' không hợp lệ.")
        except ValueError:
            errors.append(f"Năm đánh giá '{raw_year}' phải là số nguyên.")

    org_ids = _parse_org_ids(payload.get("orgIds"))

    custom_ft_list, custom_ft_map = normalize_string_code_options(payload.get("formTypeOptions"))
    active_ft_map = custom_ft_map if custom_ft_list else FORM_TYPE_LABELS
    custom_stream_list, custom_stream_map = normalize_stream_options(payload.get("reviewStreams"))
    default_stream_map = {s["code"]: s["name"] for s in REVIEW_STREAMS}
    active_stream_map = custom_stream_map if custom_stream_list else default_stream_map

    if not check_phase_id:
        errors.append("Chưa chọn kỳ đánh giá.")
    else:
        raw_phases = payload.get("checkPhases")
        if isinstance(raw_phases, list) and raw_phases:
            valid_phase_ids = {
                str(p.get("id") or "").strip()
                for p in raw_phases
                if isinstance(p, dict) and str(p.get("id") or "").strip()
            }
            if valid_phase_ids and check_phase_id not in valid_phase_ids:
                errors.append(f"Kỳ đánh giá (ID {check_phase_id}): Không có trong danh sách.")

    unsupported_structure = False
    if form_type not in active_ft_map:
        if custom_ft_list and form_type:
            errors.append(f"Loại biểu mẫu ({form_type}): Không có trong danh sách.")
        else:
            errors.append(
                f"Loại biểu mẫu phải là một trong: {', '.join(active_ft_map.values())}."
            )
        unsupported_structure = True
    elif form_type not in FORM_TYPES:
        errors.append(f"Loại biểu mẫu {active_ft_map[form_type]}: Chưa hỗ trợ tạo trên thẻ.")
        unsupported_structure = True

    if stream_code not in active_stream_map:
        if custom_stream_list and stream_code:
            errors.append(f"Luồng đánh giá ({stream_code}): Không có trong danh sách.")
        else:
            errors.append(
                f"Luồng đánh giá phải là một trong: {', '.join(active_stream_map.values())}."
            )
        unsupported_structure = True
    elif stream_code not in VALID_STREAM_CODES:
        errors.append(f"Luồng đánh giá {active_stream_map[stream_code]}: Chưa hỗ trợ tạo trên thẻ.")
        unsupported_structure = True

    if not org_ids:
        errors.append("Chưa chọn đơn vị áp dụng.")
    else:
        _check_missing_orgs(org_ids, payload.get("orgUnits"), errors)

    # Phase cross-checks if phase info provided
    phase_start = str(payload.get("phaseStartDate") or "").strip()
    phase_end = str(payload.get("phaseEndDate") or "").strip()
    if phase_start and start_date and _is_valid_date_iso(phase_start) and _is_valid_date_iso(start_date):
        if start_date < phase_start:
            warnings.append(
                f"Thời gian biểu mẫu vượt thời gian kỳ ({_fmt_date_iso(phase_start)} → {_fmt_date_iso(phase_end)})."
            )
    if phase_end and end_date and _is_valid_date_iso(phase_end) and _is_valid_date_iso(end_date):
        if end_date > phase_end and not any("vượt thời gian kỳ" in w for w in warnings):
            warnings.append(
                f"Thời gian biểu mẫu vượt thời gian kỳ ({_fmt_date_iso(phase_start)} → {_fmt_date_iso(phase_end)})."
            )

    form_config_str = ""
    summary_lines: list[str] = []

    if unsupported_structure:
        return {
            "valid": False,
            "errors": errors,
            "warnings": warnings,
            "summaryLines": summary_lines,
            "formConfig": "",
        }

    if form_type == "OFF":
        summary_lines.append("Cấu hình: Không cần")
    elif form_type == "360NF" and stream_code == "360NF":
        configs_in = payload.get("simpleConfigs") or []
        if not configs_in:
            errors.append("Chưa nhập thang điểm cho biểu mẫu Đánh giá 360.")
        configs = []
        weights_labels = []
        for idx, c in enumerate(configs_in):
            w = str(c.get("weight") or "").strip()
            if not w:
                errors.append(f"Dòng thang điểm {idx + 1}: thiếu giá trị Điểm.")
            desc = _bilingual_json(c.get("vi", ""), c.get("en", ""), shared_labels, f"Thang điểm {w or idx + 1}")
            configs.append({"Weight": w, "Description": desc})
            weights_labels.append(w)
        arr = [
            {
                "GroupName": json.dumps({"vi": "", "en": ""}, ensure_ascii=False, separators=(",", ":")),
                "IsHrEditable": False,
                "IsShowTargetWeight": False,
                "GroupWeight": 0,
                "GroupOrder": 0,
                "CaculateType": "SO",
                "Configs": configs,
                "FormConfigChild": None,
                "Targets": None,
            }
        ]
        form_config_str = json.dumps(arr, ensure_ascii=False, separators=(",", ":"))
        summary_lines.append(f"{len(configs)} mức thang điểm ({', '.join(weights_labels)})")
    elif form_type in ("NV", "LD") or (form_type == "360NF" and stream_code == "360NF_WEIGHT"):
        groups_in = payload.get("groups") or []
        if not groups_in:
            errors.append("Chưa có đầu mục lớn nào.")
        is_360_weight = form_type == "360NF" and stream_code == "360NF_WEIGHT"
        total_group_weight = 0.0
        result_groups = []

        for g_idx, g in enumerate(groups_in):
            g_name_vi = str(g.get("nameVi") or "").strip()
            g_name_en = str(g.get("nameEn") or "").strip()
            g_label = g_name_vi or g_name_en or f"Đầu mục {g_idx + 1}"
            gw_num = _parse_float(g.get("groupWeight"))
            if gw_num is None:
                errors.append(f"Đầu mục '{g_label}': tỷ trọng không hợp lệ.")
                gw_num = 0.0
            total_group_weight += gw_num

            configs = []
            scale_weights = []
            for c_idx, c in enumerate(g.get("configs") or []):
                w = str(c.get("weight") or "").strip()
                if not w:
                    errors.append(f"Đầu mục '{g_label}', thang điểm {c_idx + 1}: thiếu Điểm.")
                desc = _bilingual_json(
                    c.get("vi", ""),
                    c.get("en", ""),
                    shared_labels,
                    f"{g_label} - Điểm {w or c_idx + 1}",
                )
                configs.append({"Weight": w, "Description": desc})
                scale_weights.append(w)

            group_obj: dict[str, Any] = {
                "GroupName": _bilingual_json(g_name_vi, g_name_en, shared_labels, g_label),
                "IsHrEditable": bool(g.get("isHrEditable", False)),
                "IsShowTargetWeight": bool(g.get("isShowTargetWeight", False)),
                "GroupWeight": _weight_str(g.get("groupWeight")),
                "GroupOrder": g_idx,
                "CaculateType": "SO",
                "Configs": configs,
            }

            if is_360_weight:
                targets_in = g.get("targets") or []
                if not targets_in:
                    warnings.append(f"Đầu mục {g_label} chưa có tiêu chí.")
                    group_obj["FormConfigChild"] = None
                    group_obj["Targets"] = None
                    summary_lines.append(
                        f"{g_label} ({_weight_str(g.get('groupWeight'))}%): {len(configs)} mức thang điểm ({', '.join(scale_weights)}) · 0 tiêu chí"
                    )
                else:
                    t_sum = 0.0
                    targets_out = []
                    for t_idx, t in enumerate(targets_in):
                        tw = _parse_float(t.get("weight"))
                        if tw is None:
                            errors.append(f"Đầu mục '{g_label}', tiêu chí {t_idx + 1}: trọng số không hợp lệ.")
                            tw = 0.0
                        t_sum += tw
                        targets_out.append(
                            {
                                "TargetName": _bilingual_json(
                                    t.get("nameVi", ""),
                                    t.get("nameEn", ""),
                                    shared_labels,
                                    f"{g_label} - Tiêu chí {t_idx + 1}",
                                ),
                                "Weight": _weight_str(t.get("weight")),
                                "TargetValue": "",
                                "Target": "",
                                "Order": t_idx,
                            }
                        )
                    if abs(t_sum - 100.0) >= WEIGHT_TOLERANCE:
                        errors.append(
                            f"Đầu mục '{g_label}': tổng trọng số tiêu chí là {t_sum:g}% (cần bằng 100%, đã đọc {len(targets_in)} tiêu chí)."
                        )
                    group_obj["FormConfigChild"] = None
                    group_obj["Targets"] = targets_out
                    summary_lines.append(
                        f"{g_label} ({_weight_str(g.get('groupWeight'))}%): {len(configs)} mức thang điểm ({', '.join(scale_weights)}) · {len(targets_in)} tiêu chí, tổng trọng số {t_sum:g}%"
                    )
            else:
                children_in = g.get("children") or []
                children_out = []
                for ch_idx, ch in enumerate(children_in):
                    ch_label = str(ch.get("nameVi") or ch.get("nameEn") or f"Mục nhỏ {ch_idx + 1}").strip()
                    t_out = []
                    for t_idx, t in enumerate(ch.get("targets") or []):
                        t_out.append(
                            {
                                "TargetName": _bilingual_json(
                                    t.get("nameVi", ""),
                                    t.get("nameEn", ""),
                                    shared_labels,
                                    f"{ch_label} - Tiêu chí {t_idx + 1}",
                                ),
                                "Weight": _weight_str(t.get("weight")),
                                "TargetValue": "",
                                "Target": "",
                                "Order": t_idx,
                                "Metric1": None,
                            }
                        )
                    children_out.append(
                        {
                            "GroupName": _bilingual_json(
                                ch.get("nameVi", ""),
                                ch.get("nameEn", ""),
                                shared_labels,
                                ch_label,
                            ),
                            "GroupWeight": _weight_str(ch.get("groupWeight")),
                            "GroupOrder": ch_idx,
                            "CaculateType": None,
                            "Configs": None,
                            "IsTargetWeightEditable": bool(ch.get("isTargetWeightEditable", False)),
                            "BonusPoint": 0,
                            "Targets": t_out,
                        }
                    )
                group_obj["FormConfigChild"] = children_out or None
                group_obj["IsTargetWeightEditable"] = False
                group_obj["BonusPoint"] = 0
                group_obj["Targets"] = None
                summary_lines.append(
                    f"{g_label} ({_weight_str(g.get('groupWeight'))}%): {len(configs)} mức thang điểm ({', '.join(scale_weights)})"
                    + (f" · {len(children_out)} đầu mục nhỏ" if children_out else "")
                )

            result_groups.append(group_obj)

        if groups_in and abs(total_group_weight - 100.0) >= WEIGHT_TOLERANCE:
            errors.append(
                f"Tổng tỷ trọng các đầu mục lớn là {total_group_weight:g}% (cần bằng 100%)."
            )

        if not errors:
            form_config_str = json.dumps(result_groups, ensure_ascii=False, separators=(",", ":"))

    if shared_labels:
        warnings.append(f"Dùng chung nội dung Việt/Anh cho: {', '.join(shared_labels[:12])}" + ("..." if len(shared_labels) > 12 else ""))

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "summaryLines": summary_lines,
        "formConfig": form_config_str if not errors else "",
    }
