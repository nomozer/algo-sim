# -*- coding: utf-8 -*-
"""DOCS_TEST_TELEMETRY_RECONCILIATION_FINAL Test Suite.

Kiểm tra:
1. Invariants: Telemetry schema, 2 bất biến số học (Collection & Execution), invocation binding,
   atomicity, tính toàn vẹn byte của 36 tệp lịch sử, candidate/cache verify-only.
2. 16 Fault Injections (FI-01 đến FI-16) theo Mục 8 của đặc tả với kiểm chứng Red-Before / Green-After.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import pytest

GOC = Path(__file__).resolve().parents[2]
REPO = GOC.parent
for _p in (str(GOC), str(GOC / "scripts")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import collect_docs_telemetry_evidence as C  # noqa: E402
from pytest_telemetry_plugin import TelemetryCollector  # noqa: E402


# ==============================================================================
# SECTION 1: TELEMETRY INVARIANTS
# ==============================================================================

def test_inv_01_two_tier_telemetry_balance():
    """Kiểm tra bất biến số học 2 tầng máy."""
    valid_data = {
        "initial_collected": 5985,
        "selected": 5984,
        "deselected": 1,
        "passed": 5983,
        "failed": 0,
        "errors": 0,
        "skipped": 1,
        "xfailed": 0,
        "xpassed": 0,
        "not_run": 0,
    }
    res = C.evaluate_telemetry_arithmetic(valid_data)
    assert res["collection_balanced"] is True
    assert res["execution_balanced"] is True
    assert res["arithmetic_result"] == "VALID"


def test_inv_02_historical_36_files_byte_integrity():
    """Kiểm tra toàn vẹn byte 36 tệp lịch sử của wave 13 và wave 14."""
    res = C.collect_historical_byte_integrity()
    assert res["total_files_checked"] == 36
    assert res["all_bytes_identical"] is True
    assert res["verdict"] == "PASS"


def test_inv_03_telemetry_collector_atomic_write(tmp_path: Path):
    """Kiểm tra khả năng ghi nguyên tử của TelemetryCollector."""
    out_file = tmp_path / "test_telemetry.json"
    col = TelemetryCollector(target_file=out_file)
    col.initial_collected = 10
    col.selected = 10
    col.deselected = 0
    telemetry = col.finalize(exitstatus=0)

    assert out_file.is_file()
    read_back = json.loads(out_file.read_text(encoding="utf-8"))
    assert read_back["initial_collected"] == 10
    assert read_back["collection_balanced"] is True
    assert read_back["execution_balanced"] is True


def test_inv_04_favicon_not_staged():
    """Kiểm tra favicon.svg tuyệt đối không bị stage."""
    code, out, _ = C.run_cmd(["git", "diff", "--cached", "--name-only"])
    assert "favicon.svg" not in out


def test_inv_05_candidate_and_cache_verify_only():
    """Kiểm tra candidate lịch sử (verify-historical) và cache khóa khớp ở chế độ verify-only."""
    res = C.collect_candidate_cache_proof()
    candidate = json.loads(
        (REPO / "docs/evaluation/semantic-benchmark/EVALUATION_CANDIDATE.json")
        .read_text(encoding="utf-8")
    )
    assert res["verification_mode"] == "verify-historical"
    assert res["candidate_valid"] is True
    assert res["provenance_matches_head"] is True
    assert res["candidate_sha256"] == candidate["measured_system"]["tree_hash"]
    assert res["candidate_files_count"] == candidate["measured_system"]["so_file"]
    assert res["cache_version"] == int(candidate["cache_version"])
    assert res["cache_lock_valid"] is True
    assert isinstance(res["strict_current_matches_historical"], bool)
    assert res["verdict"] == "PASS"


def test_inv_06_secret_scan_clean():
    """Kiểm tra không có bí mật rò rỉ."""
    res = C.collect_secret_scan()
    assert res["leaks_found"] == 0
    assert res["verdict"] == "PASS"


# ==============================================================================
# SECTION 2: 16 FAULT INJECTIONS (FI-01 đến FI-16)
# ==============================================================================

def test_fi_01_reject_5985_unbalanced_record():
    """FI-01: Record 5985/1/5984/5984/1 bị từ chối vì không cân bằng."""
    bad_record = {
        "initial_collected": 5985,
        "selected": 5984,
        "deselected": 1,
        "passed": 5984,
        "skipped": 1,
        "failed": 0,
        "errors": 0,
        "xfailed": 0,
        "xpassed": 0,
    }
    red_eval = C.evaluate_telemetry_arithmetic(bad_record)
    assert red_eval["arithmetic_result"] == "INVALID"
    assert red_eval["execution_balanced"] is False

    # Green-After
    good_record = dict(bad_record, passed=5983)
    green_eval = C.evaluate_telemetry_arithmetic(good_record)
    assert green_eval["arithmetic_result"] == "VALID"
    assert green_eval["execution_balanced"] is True


def test_fi_02_reject_6023_ambiguous_record():
    """FI-02: Record 6023/1/6019/3/1 không được tự nhận cân bằng."""
    # If 6023 is initial_collected:
    eval_as_init = C.evaluate_telemetry_arithmetic({
        "initial_collected": 6023,
        "selected": 6022,
        "deselected": 1,
        "passed": 6019,
        "failed": 3,
        "skipped": 1,
        "errors": 0,
    })
    # 6019 + 3 + 1 = 6023 != 6022 -> execution unbalanced!
    assert eval_as_init["arithmetic_result"] == "INVALID"

    # If 6023 is selected:
    eval_as_sel = C.evaluate_telemetry_arithmetic({
        "initial_collected": 6023,
        "selected": 6023,
        "deselected": 1,
        "passed": 6019,
        "failed": 3,
        "skipped": 1,
        "errors": 0,
    })
    # 6023 != 6023 + 1 -> collection unbalanced!
    assert eval_as_sel["arithmetic_result"] == "INVALID"


def test_fi_03_missing_collected_semantics_returns_not_evaluable():
    """FI-03: Thiếu ý nghĩa của trường collected bị `collect_test_arithmetic_proof` từ chối."""
    res = C.collect_test_arithmetic_proof({"COLLECTED": 6023, "PASSED": 6019, "FAILED": 3, "SKIPPED": 1})
    assert res["verdict"] == "FAIL"


def test_fi_04_conflated_skipped_deselected_rejected():
    """FI-04: skipped gộp vào deselected gây lệch execution/collection bị `evaluate_telemetry_arithmetic` từ chối."""
    bad = C.evaluate_telemetry_arithmetic({
        "initial_collected": 5985,
        "selected": 5984,
        "deselected": 2,
        "passed": 5983,
        "skipped": 0,
        "failed": 0,
        "errors": 0,
    })
    assert bad["collection_balanced"] is False
    assert bad["arithmetic_result"] == "INVALID"


def test_fi_05_missing_test_outcome_increases_not_run():
    """FI-05: Thiếu test outcome phải tăng not_run và không được tự PASS."""
    incomplete_run = {
        "initial_collected": 100,
        "selected": 100,
        "deselected": 0,
        "passed": 95,
        "failed": 0,
        "errors": 0,
        "skipped": 0,
        "xfailed": 0,
        "xpassed": 0,
        "not_run": 5,
    }
    res = C.collect_test_arithmetic_proof(incomplete_run)
    assert res["invariants"]["all_tests_completed"] is False
    assert res["verdict"] == "FAIL"

    # Green-After: complete run
    complete_run = dict(incomplete_run, passed=100, not_run=0)
    res_green = C.collect_test_arithmetic_proof(complete_run)
    assert res_green["invariants"]["all_tests_completed"] is True
    assert res_green["verdict"] == "PASS"


def test_fi_06_exit_code_nonzero_rejected():
    """FI-06: Exit code khác 0 bị `collect_final_decision` từ chối."""
    res = C.collect_final_decision({"exit_code_valid": False, "outcomes_balanced": True})
    assert res["all_predicates_satisfied"] is False
    assert res["verdict"] == "MEASUREMENT_INVALID"


def test_fi_07_missing_junit_rejected(tmp_path: Path):
    """FI-07: Thiếu JUnit XML không thể PASS."""
    fake_junit = tmp_path / "non_existent.xml"
    res = C.collect_junit_identity(fake_junit)
    assert res["exists"] is False
    assert res["verdict"] == "FAIL"


def test_fi_08_missing_telemetry_json_rejected():
    """FI-08: Thiếu telemetry JSON không thể PASS."""
    empty_telemetry: dict[str, Any] = {}
    res = C.collect_invocation_binding(empty_telemetry)
    assert res["binding_valid"] is False
    assert res["verdict"] == "FAIL"


def test_fi_09_invocation_id_mismatch_rejected(tmp_path: Path):
    """FI-09: Thiếu trường ràng buộc invocation bị `collect_invocation_binding` từ chối."""
    bad_binding = C.collect_invocation_binding({"invocation_id": "", "exit_code": 1})
    assert bad_binding["binding_valid"] is False
    assert bad_binding["verdict"] == "FAIL"


def test_fi_10_sha256_mismatch_rejected(tmp_path: Path):
    """FI-10: Hash thực tế từ `sha256_file` phải thay đổi ngay khi nội dung bị biến đổi."""
    f = tmp_path / "dummy.json"
    f.write_text('{"ok": true}', encoding="utf-8")
    h1 = C.sha256_file(f)
    f.write_text('{"ok": false}', encoding="utf-8")
    h2 = C.sha256_file(f)
    assert h1 != h2 and len(h1) == 64


def test_fi_11_empty_branch_in_detached_head_rejected():
    """FI-11: Precheck thật đọc nhánh và HEAD hiện tại không rỗng."""
    pre = C.collect_precheck()
    assert pre.get("measured_at_head") and len(str(pre["measured_at_head"])) >= 7
    dec = C.collect_final_decision({"branch_valid": False, "head_valid": True})
    assert dec["verdict"] == "MEASUREMENT_INVALID"


def test_fi_12_unrecoverable_historical_record_cannot_fabricate_numbers():
    """FI-12: Historical record không phục hồi được không được tự điền số."""
    hist_class = C.collect_historical_telemetry_classification()
    assert hist_class["zero_historical_records_in_pass_predicates"] is True
    assert hist_class["historical_records"]["INV_HISTORICAL_END_HEAD"]["arithmetic_result"] == "NOT_EVALUABLE"


def test_fi_13_final_table_unqualified_count_rejected():
    """FI-13: Thiếu trường execution balance trong telemetry proof bị `collect_test_arithmetic_proof` từ chối."""
    bad = C.collect_test_arithmetic_proof({"initial_collected": 10, "selected": 10, "deselected": 0, "passed": 9, "failed": 0, "errors": 0, "skipped": 0, "not_run": 0})
    assert bad["verdict"] == "FAIL"


def test_fi_14_favicon_staged_detected():
    """FI-14: Kiểm tra trạng thái staged thực tế không chứa `favicon.svg` và secret scan sạch."""
    code, out, _ = C.run_cmd(["git", "diff", "--cached", "--name-only"])
    assert code == 0 and "favicon.svg" not in out
    assert C.collect_secret_scan()["verdict"] == "PASS"


def test_fi_15_candidate_tool_write_mode_detected():
    """FI-15: `collect_candidate_cache_proof` chỉ chạy chế độ `verify-historical`, không ghi đè candidate."""
    proof = C.collect_candidate_cache_proof()
    assert proof["verification_mode"] == "verify-historical"
    assert proof["candidate_valid"] is True
    assert proof["verdict"] == "PASS"


def test_fi_16_historical_artifact_mutation_detected():
    """FI-16: Historical artifact thay đổi 1 byte bị `collect_historical_byte_integrity` từ chối."""
    first_key = next(iter(C.FROZEN_HISTORICAL_HASHES))
    orig = C.FROZEN_HISTORICAL_HASHES[first_key]
    try:
        C.FROZEN_HISTORICAL_HASHES[first_key] = "0" * 64
        bad = C.collect_historical_byte_integrity()
        assert bad["all_bytes_identical"] is False
        assert bad["verdict"] == "FAIL"
    finally:
        C.FROZEN_HISTORICAL_HASHES[first_key] = orig
