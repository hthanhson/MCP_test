"""Unit tests for ILVG request validation and QTNS formConfig builder."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from mcp_core.validators import build_form_config, validate_request_action  # noqa: E402


def test_validate_request_action_blocks_forbidden_types():
    res = validate_request_action(
        {
            "mode": "cap_nhat_yeu_cau",
            "requests": [
                {"requestId": "1001", "requestTypeId": 1, "action": "Hủy"},
                {"requestId": "1002", "requestTypeId": 25, "action": "Hủy"},
                {"requestId": "1003", "requestTypeId": 20, "action": "Hủy"},
            ],
        }
    )
    assert res["valid"] is False
    assert len(res["errors"]) == 3
    assert all(row["blocked"] for row in res["rows"])
    assert "gửi mail cho requester" in res["errors"][0]
    assert "gửi mail cho requester" in res["errors"][1]
    assert "ghi note" not in res["errors"][0].lower()
    assert "ghi note" not in res["errors"][1].lower()
    # Error messages must use names, not numeric type codes
    assert "loại 1 " not in res["errors"][0]
    assert "loại 25 " not in res["errors"][1]
    assert "loại 20 " not in res["errors"][2]


def test_business_labels_and_dd_mm_yyyy_errors():
    bad = validate_request_action(
        {
            "mode": "cap_nhat_yeu_cau",
            "requests": [
                {
                    "requestId": "19330129.1",
                    "requestTypeId": "2",
                    "action": "Hủy",
                    "newProcessStatusId": "4",
                    "startDate": "20261332",
                    "startTime": "259900",
                }
            ],
        }
    )
    assert bad["valid"] is False
    assert any("dd/MM/yyyy" in e and "32/13/2026" in e for e in bad["errors"])
    assert any("HH:mm" in e and "25:99" in e for e in bad["errors"])
    assert all("YYYYMMDD" not in e and "HHMMSS" not in e for e in bad["errors"])
    assert bad["rows"][0]["requestTypeId"] == 2
    assert bad["rows"][0]["newProcessStatusId"] == 4

    bad_form = build_form_config(
        {
            "mode": "create_form",
            "name": "BM",
            "checkPhaseId": "10",
            "formType": "BAD",
            "reviewStreamCode": "BAD_STREAM",
            "startDate": "2027-01-01",
            "endDate": "2027-01-31",
            "orgIds": "45002501",
        }
    )
    assert any("Tắt / không đánh giá" in e and "360NF" not in e for e in bad_form["errors"])
    assert any("360 - Tỷ trọng" in e and "360NF_WEIGHT" not in e for e in bad_form["errors"])

    sw = build_form_config(
        {
            "mode": "switch_pool",
            "poolId": "102",
            "poolName": "Pool KPI CNTT",
            "employeeId": "VG01",
            "employeeName": "Nguyễn A",
            "role": "nguoi_danh_gia",
            "newPersonId": "VG02",
            "newPersonName": "Trần B",
        }
    )
    assert sw["valid"] is True
    assert "Pool: Pool KPI CNTT" in sw["summaryLines"]
    assert "Vai trò: Người đánh giá (QLTT)" in sw["summaryLines"]
    assert not any("nguoi_danh_gia" in line for line in sw["summaryLines"])

    sw_no_name = build_form_config(
        {
            "mode": "switch_pool",
            "poolId": "102",
            "employeeId": "VG01",
            "role": "nguoi_uy_quyen",
        }
    )
    assert "Pool: Chưa có tên (ID 102)" in sw_no_name["summaryLines"]


def test_status_2_approved_rules():
    ok = validate_request_action(
        {
            "mode": "cap_nhat_yeu_cau",
            "requests": [
                {"requestId": "19330129.1", "requestTypeId": "2", "action": "Cập nhật", "newProcessStatusId": "2"},
            ],
        }
    )
    assert ok["valid"] is True
    assert ok["rows"][0]["newProcessStatusId"] == 2
    assert ok["rows"][0]["newStatusLabel"] == "Đã duyệt"

    bad = validate_request_action(
        {
            "mode": "cap_nhat_yeu_cau",
            "requests": [
                {"requestId": "19330129.1", "requestTypeId": "2", "action": "Hủy", "newProcessStatusId": "2"},
            ],
        }
    )
    assert bad["valid"] is False
    assert any("Đã duyệt" in e and "Cập nhật" in e for e in bad["errors"])


def test_missing_or_invalid_action_rejected_no_default_cancel():
    res = validate_request_action(
        {
            "mode": "cap_nhat_yeu_cau",
            "requests": [
                {"requestId": "19330129.1", "requestTypeId": "2"},
                {"requestId": "19330130.1", "requestTypeId": "2", "action": "Xóa"},
                {"requestId": "19330131.1", "requestTypeId": "2", "action": "H"},
            ],
        }
    )
    assert res["valid"] is False
    assert len(res["errors"]) == 3
    for idx, row in enumerate(res["rows"]):
        assert row["blocked"] is True
        assert row["newProcessStatusId"] is None
        assert f"Dòng {idx + 1}" in res["errors"][idx]
        assert "chưa rõ thao tác" in res["errors"][idx].lower()


def test_dynamic_options_and_hard_blocks():
    from mcp_core.config import FORBIDDEN_ADMIN_UPDATE_TYPES
    from mcp_core.validators import normalize_code_options

    # 1. With custom options (preserves order, skips bad/missing/non-numeric/dupes)
    raw_st = [
        {"code": "12", "label": "Chờ HR"},
        {"code": "2", "label": "Đã phê duyệt (tùy chỉnh)"},
        {"code": "12", "label": "Trùng phải bỏ"},
        {"code": "abc", "label": "Không phải số"},
        {"code": "", "label": "Thiếu code"},
        {"code": "5", "label": ""},
    ]
    raw_types = [
        {"code": "30", "label": "Loại đơn mới"},
        {"code": "2", "label": "Nghỉ phép (tùy chỉnh)"},
        {"code": "02", "label": "Trùng 02"},
        {"code": "1", "label": "Cố mở khóa loại bị chặn"},
        {"code": "20", "label": "Cố mở khóa BHXH"},
    ]
    sel_types, map_types = normalize_code_options(raw_types, blocked_codes=FORBIDDEN_ADMIN_UPDATE_TYPES)
    assert sel_types == [
        {"code": "30", "label": "Loại đơn mới"},
        {"code": "2", "label": "Nghỉ phép (tùy chỉnh)"},
    ]
    assert map_types[1] == "Cố mở khóa loại bị chặn"

    ok = validate_request_action(
        {
            "mode": "cap_nhat_yeu_cau",
            "statusOptions": raw_st,
            "requestTypeOptions": raw_types,
            "requests": [
                {
                    "requestId": "9001",
                    "requestTypeId": "30",
                    "requestTypeName": "Tên dòng thấp hơn ưu tiên",
                    "action": "Cập nhật",
                    "newProcessStatusId": "12",
                    "newStatusLabel": "Tên dòng thấp hơn",
                }
            ],
        }
    )
    assert ok["valid"] is True
    assert ok["rows"][0]["requestTypeName"] == "Loại đơn mới"
    assert ok["rows"][0]["newStatusLabel"] == "Chờ HR"

    # Priority fallback: row label -> default table -> "Chưa rõ"
    fb = validate_request_action(
        {
            "mode": "cap_nhat_yeu_cau",
            "requests": [
                {"requestId": "9002", "requestTypeId": "99", "requestTypeName": "Từ dòng", "action": "Cập nhật", "newProcessStatusId": "88"},
                {"requestId": "9003", "requestTypeId": "77", "action": "Cập nhật", "newProcessStatusId": "4"},
            ],
        }
    )
    assert fb["valid"] is True
    assert fb["rows"][0]["requestTypeName"] == "Từ dòng"
    assert fb["rows"][0]["newStatusLabel"] == "Chưa rõ"
    assert fb["rows"][1]["requestTypeName"] == "Chưa rõ"
    assert fb["rows"][1]["newStatusLabel"] == "Đã hủy"

    # 2. Without options: default behavior unchanged & code 2 still blocked with Hủy
    no_opt = validate_request_action(
        {
            "mode": "cap_nhat_yeu_cau",
            "requests": [
                {"requestId": "9004", "requestTypeId": "2", "action": "Hủy", "newProcessStatusId": "2"},
            ],
        }
    )
    assert no_opt["valid"] is False
    assert any("Đã duyệt" in e and "Cập nhật" in e for e in no_opt["errors"])

    # 3. Trying to override blocked types via requestTypeOptions MUST still be blocked
    blocked_attempt = validate_request_action(
        {
            "mode": "cap_nhat_yeu_cau",
            "requestTypeOptions": raw_types,
            "requests": [
                {"requestId": "9005", "requestTypeId": "1", "action": "Hủy"},
                {"requestId": "9006", "requestTypeId": "20", "action": "Cập nhật", "newProcessStatusId": "12"},
            ],
        }
    )
    assert blocked_attempt["valid"] is False
    assert all(r["blocked"] for r in blocked_attempt["rows"])
    assert "Cố mở khóa loại bị chặn" in blocked_attempt["errors"][0]
    assert "Cố mở khóa BHXH" in blocked_attempt["errors"][1]


def test_validate_request_action_valid_and_unknown_type():
    ok = validate_request_action(
        {
            "mode": "cap_nhat_yeu_cau",
            "requests": [
                {
                    "requestId": "19330129.1",
                    "requestTypeId": 2,
                    "action": "Hủy",
                    "newProcessStatusId": 4,
                    "startDate": "20261220",
                    "endDate": "20261221",
                    "startTime": "083000",
                    "endTime": "173000",
                }
            ],
        }
    )
    assert ok["valid"] is True
    assert ok["errors"] == []

    bad = validate_request_action(
        {
            "mode": "cap_nhat_yeu_cau",
            "requests": [
                {
                    "requestId": "19330410.1",
                    "requestTypeId": "?",
                    "action": "Cập nhật",
                    "newProcessStatusId": "?",
                    "startDate": "2026-12-20",
                    "startTime": "999999",
                }
            ],
        }
    )
    assert bad["valid"] is False
    assert len(bad["errors"]) == 4


def test_build_form_config_360_weight_nested_json_no_metric1():
    res = build_form_config(
        {
            "mode": "create_form",
            "name": "BM 360 Q1/2027",
            "checkPhaseId": "512",
            "phaseStartDate": "2027-01-01",
            "phaseEndDate": "2027-03-31",
            "formType": "360NF",
            "reviewStreamCode": "360NF_WEIGHT",
            "startDate": "2027-01-01",
            "endDate": "2027-03-31",
            "orgIds": ["45002501"],
            "groups": [
                {
                    "nameVi": "Năng lực",
                    "nameEn": "",
                    "groupWeight": "100",
                    "configs": [{"weight": "N/A", "vi": "Không áp dụng", "en": "N/A"}],
                    "targets": [
                        {"nameVi": "A", "nameEn": "A", "weight": "33.33333333"},
                        {"nameVi": "B", "nameEn": "B", "weight": "33.33333333"},
                        {"nameVi": "C", "nameEn": "C", "weight": "33.33333333"},
                    ],
                }
            ],
        }
    )
    assert res["valid"] is True
    assert any("Dùng chung nội dung Việt/Anh" in w for w in res["warnings"])
    parsed = json.loads(res["formConfig"])
    assert len(parsed) == 1
    assert json.loads(parsed[0]["GroupName"]) == {"vi": "Năng lực", "en": "Năng lực"}
    assert "Metric1" not in parsed[0]["Targets"][0]
    assert parsed[0]["Targets"][0]["Weight"] == "33.33333333"


def test_build_form_config_rejects_bad_weight_and_dates():
    res = build_form_config(
        {
            "mode": "create_form",
            "name": "Sai",
            "checkPhaseId": "512",
            "formType": "NV",
            "reviewStreamCode": "1NF",
            "startDate": "2027-05-01",
            "endDate": "2027-04-01",
            "orgIds": ["45002501"],
            "groups": [{"nameVi": "G1", "groupWeight": "70", "configs": []}],
        }
    )
    assert res["valid"] is False
    assert any("Ngày kết thúc" in e for e in res["errors"])
    assert any("Tổng tỷ trọng" in e for e in res["errors"])


def test_build_form_config_nv_includes_metric1_null():
    res = build_form_config(
        {
            "mode": "create_form",
            "name": "BM NV",
            "checkPhaseId": "10",
            "formType": "NV",
            "reviewStreamCode": "1NF",
            "startDate": "2027-01-01",
            "endDate": "2027-01-31",
            "orgIds": "45002501",
            "groups": [
                {
                    "nameVi": "Nhóm 1",
                    "nameEn": "Group 1",
                    "groupWeight": "100",
                    "configs": [{"weight": "1", "vi": "Đạt", "en": "Pass"}],
                    "children": [
                        {
                            "nameVi": "Con 1",
                            "nameEn": "Child 1",
                            "groupWeight": "100",
                            "targets": [{"nameVi": "KPI 1", "nameEn": "KPI 1", "weight": "100"}],
                        }
                    ],
                }
            ],
        }
    )
    assert res["valid"] is True
    parsed = json.loads(res["formConfig"])
    assert parsed[0]["FormConfigChild"][0]["Targets"][0]["Metric1"] is None


def test_build_form_config_off_empty():
    res = build_form_config(
        {
            "mode": "create_form",
            "name": "BM OFF",
            "checkPhaseId": "10",
            "formType": "OFF",
            "reviewStreamCode": "0NF",
            "year": "2027",
            "startDate": "2027-01-01",
            "endDate": "2027-01-31",
            "orgIds": "45002501, 45000010",
        }
    )
    assert res["valid"] is True
    assert res["formConfig"] == ""


def test_string_numeric_coercion_and_invalid_year():
    ok = validate_request_action(
        {
            "mode": "cap_nhat_yeu_cau",
            "requests": [
                {"requestId": "7949117.1", "requestTypeId": " 2 ", "action": "Hủy", "newProcessStatusId": "4"},
            ],
        }
    )
    assert ok["valid"] is True
    assert ok["rows"][0]["requestTypeId"] == 2
    assert ok["rows"][0]["newProcessStatusId"] == 4

    bad_year = build_form_config(
        {
            "mode": "create_form",
            "name": "BM",
            "checkPhaseId": "10",
            "formType": "OFF",
            "reviewStreamCode": "0NF",
            "year": "abc",
            "startDate": "2027-01-01",
            "endDate": "2027-01-31",
            "orgIds": "45002501",
        }
    )
    assert bad_year["valid"] is False
    assert any("Năm đánh giá" in e for e in bad_year["errors"])


def test_edit_phase_quarter_date_validation():
    ok = build_form_config(
        {
            "mode": "edit_phase",
            "orgIds": "45002501,45000010",
            "quarterStartDate": "2026-10-01",
            "quarterEndDate": "2026-12-31",
        }
    )
    assert ok["valid"] is True
    assert any("Thời gian quý" in line for line in ok["summaryLines"])

    bad = build_form_config(
        {
            "mode": "edit_phase",
            "quarterStartDate": "2026-12-31",
            "quarterEndDate": "2026-10-01",
        }
    )
    assert bad["valid"] is False
    assert any("quý" in e.lower() for e in bad["errors"])


def test_review_builder_dynamic_options_missing_and_unsupported():
    # 1. Missing phase / org / stream from agent-sent lists -> "Không có trong danh sách"
    missing = build_form_config(
        {
            "mode": "create_form",
            "name": "BM test",
            "checkPhaseId": "999",
            "checkPhases": [{"id": "512", "name": "Kỳ Q1/2027", "startDate": "2027-01-01", "endDate": "2027-03-31"}],
            "orgIds": "45999999",
            "orgUnits": [{"organization_id": "45002501", "organization_name": "Khối CNTT"}],
            "formType": "OFF",
            "formTypeOptions": [{"code": "OFF", "label": "Không đánh giá (tùy chỉnh)"}],
            "reviewStreamCode": "1NF",
            "reviewStreams": [{"code": "CUSTOM_S", "name": "Luồng riêng"}],
            "startDate": "2027-01-01",
            "endDate": "2027-01-31",
        }
    )
    assert missing["valid"] is False
    assert missing["formConfig"] == ""
    assert any("Kỳ đánh giá" in e and "Không có trong danh sách" in e for e in missing["errors"])
    assert any("Đơn vị" in e and "Không có trong danh sách" in e for e in missing["errors"])
    assert any("Luồng đánh giá" in e and "Không có trong danh sách" in e for e in missing["errors"])

    # 2. Unsupported new formType & stream -> "Chưa hỗ trợ tạo trên thẻ", no formConfig generated
    unsup = build_form_config(
        {
            "mode": "create_form",
            "name": "BM mới",
            "checkPhaseId": "512",
            "checkPhases": [{"id": "512", "name": "Kỳ Q1/2027", "startDate": "2027-01-01", "endDate": "2027-03-31"}],
            "orgIds": "45002501",
            "orgUnits": [{"organization_id": "45002501", "organization_name": "Khối CNTT"}],
            "formType": "NEW_TYPE",
            "formTypeOptions": [{"code": "NEW_TYPE", "label": "Biểu mẫu đặc biệt"}],
            "reviewStreamCode": "NEW_STREAM",
            "reviewStreams": [{"code": "NEW_STREAM", "name": "Luồng 3 cấp"}],
            "startDate": "2027-01-01",
            "endDate": "2027-01-31",
        }
    )
    assert unsup["valid"] is False
    assert unsup["formConfig"] == ""
    assert any("Biểu mẫu đặc biệt" in e and "Chưa hỗ trợ tạo trên thẻ" in e for e in unsup["errors"])
    assert any("Luồng 3 cấp" in e and "Chưa hỗ trợ tạo trên thẻ" in e for e in unsup["errors"])

    # 3. Valid custom label for supported OFF + 0NF succeeds
    ok = build_form_config(
        {
            "mode": "create_form",
            "name": "BM OFF custom",
            "checkPhaseId": "512",
            "checkPhases": [{"id": "512", "name": "Kỳ Q1/2027", "startDate": "2027-01-01", "endDate": "2027-03-31"}],
            "orgIds": "45002501",
            "orgUnits": [{"organization_id": "45002501", "organization_name": "Khối CNTT"}],
            "formType": "OFF",
            "formTypeOptions": [{"code": "OFF", "label": "Không đánh giá (tùy chỉnh)"}],
            "reviewStreamCode": "0NF",
            "reviewStreams": [{"code": "0NF", "name": "Không cấp duyệt"}],
            "startDate": "2027-01-01",
            "endDate": "2027-01-31",
        }
    )
    assert ok["valid"] is True
    assert ok["formConfig"] == ""
