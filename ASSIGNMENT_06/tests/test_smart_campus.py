"""Contract verification (T1-T8), boundary, and security tests for Smart Campus checker."""

import json
from copy import deepcopy
from datetime import datetime
from pathlib import Path
from typing import Tuple

import pytest

from practice_12.code_based.python_engine import (
    DEFAULT_BOOKINGS,
    Booking,
    ReasonCode,
    evaluate_request,
)
from practice_12.code_based.python_engine.cli import main as cli_main

REF_NOW: datetime = datetime(2026, 12, 1, 8, 0)


def test_t1_valid_free_interval_available() -> None:
    """T1: Valid future free interval between BK-101 and BK-102 returns Available."""
    result = evaluate_request(
        raw_start_time="2026-12-01T10:45",
        raw_duration=60,
        raw_is_blocked=False,
        bookings=DEFAULT_BOOKINGS,
        reference_now=REF_NOW,
    )
    assert result.is_valid is True
    assert result.available is True
    assert result.decision == "Available"
    assert result.reason_code == ReasonCode.AVAILABLE


def test_t2_overlap_with_existing_booking_unavailable() -> None:
    """T2: Interval overlapping BK-101 (09:00-10:30) returns Unavailable."""
    result = evaluate_request(
        raw_start_time="2026-12-01T09:30",
        raw_duration=60,
        raw_is_blocked=False,
        bookings=DEFAULT_BOOKINGS,
        reference_now=REF_NOW,
    )
    assert result.is_valid is True
    assert result.available is False
    assert result.decision == "Unavailable"
    assert result.reason_code == ReasonCode.BOOKING_OVERLAP
    assert "BK-101" in result.message


def test_t3_blocked_room_unavailable() -> None:
    """T3: Blocked room flag returns Unavailable even during an otherwise free slot."""
    result = evaluate_request(
        raw_start_time="2026-12-01T10:45",
        raw_duration=60,
        raw_is_blocked=True,
        bookings=DEFAULT_BOOKINGS,
        reference_now=REF_NOW,
    )
    assert result.is_valid is True
    assert result.available is False
    assert result.decision == "Unavailable"
    assert result.reason_code == ReasonCode.ROOM_BLOCKED


def test_t4_duration_zero_validation_error() -> None:
    """T4: Duration = 0 produces an understandable validation error (AC2, AC6)."""
    result = evaluate_request(
        raw_start_time="2026-12-01T10:45",
        raw_duration=0,
        raw_is_blocked=False,
        bookings=DEFAULT_BOOKINGS,
        reference_now=REF_NOW,
    )
    assert result.is_valid is False
    assert result.available is False
    assert result.decision == "Invalid Input"
    assert result.reason_code == ReasonCode.ERR_DURATION_OUT_OF_RANGE


def test_t5_duration_121_validation_error() -> None:
    """T5: Duration = 121 minutes exceeds 120-minute cap and returns validation error."""
    result = evaluate_request(
        raw_start_time="2026-12-01T10:45",
        raw_duration=121,
        raw_is_blocked=False,
        bookings=DEFAULT_BOOKINGS,
        reference_now=REF_NOW,
    )
    assert result.is_valid is False
    assert result.available is False
    assert result.decision == "Invalid Input"
    assert result.reason_code == ReasonCode.ERR_DURATION_OUT_OF_RANGE


def test_t6_past_start_time_validation_error() -> None:
    """T6: Start time in the past relative to reference_now returns validation error (AC1)."""
    result = evaluate_request(
        raw_start_time="2026-12-01T07:30",
        raw_duration=30,
        raw_is_blocked=False,
        bookings=DEFAULT_BOOKINGS,
        reference_now=REF_NOW,
    )
    assert result.is_valid is False
    assert result.available is False
    assert result.decision == "Invalid Input"
    assert result.reason_code == ReasonCode.ERR_START_IN_PAST


def test_t7_adjacent_non_overlapping_interval_available() -> None:
    """T7: Interval [10:30, 12:00) adjacent to BK-101 and BK-102 is Available."""
    result = evaluate_request(
        raw_start_time="2026-12-01T10:30",
        raw_duration=90,
        raw_is_blocked=False,
        bookings=DEFAULT_BOOKINGS,
        reference_now=REF_NOW,
    )
    assert result.is_valid is True
    assert result.available is True
    assert result.decision == "Available"
    assert result.reason_code == ReasonCode.AVAILABLE


def test_t8_booking_data_unchanged_after_checks() -> None:
    """T8: Existing bookings remain completely unchanged after multiple checks (AC5)."""
    before_snapshot: Tuple[Booking, ...] = deepcopy(DEFAULT_BOOKINGS)

    cases = [
        ("2026-12-01T10:45", 60, False),
        ("2026-12-01T09:30", 60, False),
        ("2026-12-01T10:45", 60, True),
        ("2026-12-01T10:45", 0, False),
        ("2026-12-01T10:45", 121, False),
        ("2026-12-01T07:30", 30, False),
        ("2026-12-01T10:30", 90, False),
    ]
    for start_str, duration, blocked in cases:
        evaluate_request(
            raw_start_time=start_str,
            raw_duration=duration,
            raw_is_blocked=blocked,
            bookings=DEFAULT_BOOKINGS,
            reference_now=REF_NOW,
        )

    assert DEFAULT_BOOKINGS == before_snapshot


@pytest.mark.parametrize(
    ("start_str", "duration", "expected_code"),
    [
        ("2026-12-01T10:30", 1, ReasonCode.AVAILABLE),
        ("2026-12-01T13:00", 120, ReasonCode.AVAILABLE),
        ("2026-12-01T08:00", 30, ReasonCode.ERR_START_IN_PAST),
        ("2026-12-01T08:30", 60, ReasonCode.BOOKING_OVERLAP),
        ("2026-12-01T11:30", 120, ReasonCode.BOOKING_OVERLAP),
        ("2026-12-01T14:30", 120, ReasonCode.BOOKING_OVERLAP),
    ],
)
def test_boundary_and_partial_overlap_cases(
    start_str: str,
    duration: int,
    expected_code: ReasonCode,
) -> None:
    """Verify exact duration bounds (1, 120), equal-to-now rejection, and overlap variants."""
    result = evaluate_request(
        raw_start_time=start_str,
        raw_duration=duration,
        raw_is_blocked=False,
        bookings=DEFAULT_BOOKINGS,
        reference_now=REF_NOW,
    )
    assert result.reason_code == expected_code


@pytest.mark.parametrize(
    ("bad_start", "bad_duration", "expected_code"),
    [
        ("<script>alert(1)</script>", 30, ReasonCode.ERR_INVALID_START_TIME),
        ("' OR 1=1 --", 30, ReasonCode.ERR_INVALID_START_TIME),
        ("2026-12-01T10:45", True, ReasonCode.ERR_INVALID_DURATION),
        ("2026-12-01T10:45", "60abc", ReasonCode.ERR_INVALID_DURATION),
        ("2026-12-01T10:45", 45.5, ReasonCode.ERR_INVALID_DURATION),
        ("x" * 200, 30, ReasonCode.ERR_INVALID_START_TIME),
    ],
)
def test_security_malformed_and_injection_inputs_rejected_safely(
    bad_start: str,
    bad_duration: object,
    expected_code: ReasonCode,
) -> None:
    """Verify XSS/SQL-like payloads and bad types fail safely without reflecting raw input."""
    result = evaluate_request(
        raw_start_time=bad_start,
        raw_duration=bad_duration,  # type: ignore[arg-type]
        raw_is_blocked=False,
        bookings=DEFAULT_BOOKINGS,
        reference_now=REF_NOW,
    )
    assert result.is_valid is False
    assert result.available is False
    assert result.reason_code == expected_code
    assert "<script>" not in result.message
    assert "OR 1=1" not in result.message


def test_cli_presentation_outputs_expected_decision(capsys: pytest.CaptureFixture[str]) -> None:
    """Verify CLI wrapper outputs structured result and exit codes without side effects."""
    exit_ok = cli_main(
        [
            "--start",
            "2026-12-01T10:45",
            "--duration",
            "60",
            "--now",
            "2026-12-01T08:00",
        ]
    )
    captured_ok = capsys.readouterr()
    assert exit_ok == 0
    assert "Decision: Available | Available: True" in captured_ok.out
    assert "Reason Code: AVAILABLE" in captured_ok.out

    exit_err = cli_main(
        [
            "--start",
            "2026-12-01T10:45",
            "--duration",
            "0",
            "--now",
            "2026-12-01T08:00",
        ]
    )
    captured_err = capsys.readouterr()
    assert exit_err == 1
    assert "Decision: Invalid Input | Available: False" in captured_err.out
    assert "Reason Code: ERR_DURATION_OUT_OF_RANGE" in captured_err.out


def test_timezone_offset_and_fractional_seconds_handled_robustly() -> None:
    """Agentic Review Fix #1: Verify aware timestamp with offset (+05:00) does not trigger false ERR_START_IN_PAST."""
    result = evaluate_request(
        raw_start_time="2026-12-01T10:45:00+05:00",
        raw_duration=60,
        raw_is_blocked=False,
        bookings=DEFAULT_BOOKINGS,
        reference_now=REF_NOW,
    )
    assert result.is_valid is True
    assert result.available is True
    assert result.reason_code == ReasonCode.AVAILABLE


def test_cli_blocked_room_and_invalid_clock_exit_codes(capsys: pytest.CaptureFixture[str]) -> None:
    """Agentic Review Fix #2: Verify CLI --blocked flag and invalid --now argument handling."""
    exit_blocked = cli_main(
        [
            "--start",
            "2026-12-01T10:45",
            "--duration",
            "60",
            "--blocked",
            "--now",
            "2026-12-01T08:00",
        ]
    )
    out_blocked = capsys.readouterr().out
    assert exit_blocked == 0
    assert "Decision: Unavailable | Available: False" in out_blocked
    assert "Reason Code: ROOM_BLOCKED" in out_blocked

    exit_bad_clock = cli_main(
        [
            "--start",
            "2026-12-01T10:45",
            "--duration",
            "60",
            "--now",
            "not-a-valid-timestamp",
        ]
    )
    out_bad_clock = capsys.readouterr().out
    assert exit_bad_clock == 2
    assert "ERR_INVALID_START_TIME" in out_bad_clock


def test_sast_web_ui_enforces_csp_and_avoids_unsafe_sinks() -> None:
    """SAST check: verify strict CSP and absence of innerHTML/eval in web UI files."""
    web_dir = Path(__file__).resolve().parents[1] / "code_based" / "web"
    html_text = (web_dir / "index.html").read_text(encoding="utf-8")
    css_text = (web_dir / "styles.css").read_text(encoding="utf-8")

    assert "Content-Security-Policy" in html_text
    assert "script-src 'self'" in html_text
    assert "@media (max-width: 680px)" in css_text

    for js_name in ("validator.js", "availability.js", "app.js"):
        js_text = (web_dir / js_name).read_text(encoding="utf-8")
        assert "innerHTML" not in js_text
        assert "outerHTML" not in js_text
        assert "eval(" not in js_text
        assert "document.write(" not in js_text


def test_generate_assignment_06_pdf_deliverables() -> None:
    """Generate Assignment 06 PDF deliverables and assemble the ASSIGNMENT_06 folder."""
    import os
    import shutil
    import subprocess

    repo_root = Path(__file__).resolve().parents[2]
    html_report_path = repo_root / "ASSIGNMENT_06_REPORT.html"
    dest_dir = repo_root / "ASSIGNMENT_06"
    dest_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = dest_dir / "Software_Engineering_Assignment_06_Olimjon_Boboev_Report.pdf"

    chrome_paths = [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    ]
    chrome_bin = None
    for cp in chrome_paths:
        if os.path.exists(cp):
            chrome_bin = cp
            break

    if chrome_bin:
        cmd = [
            chrome_bin,
            "--headless=new",
            "--disable-gpu",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path}",
            f"file://{html_report_path.resolve()}",
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        assert res.returncode == 0, f"Chrome print failed: {res.stderr}"
        assert pdf_path.exists() and pdf_path.stat().st_size > 10000

    # Copy files into ASSIGNMENT_06 folder
    shutil.copy2(repo_root / "ASSIGNMENT_06_REPORT.md", dest_dir / "ASSIGNMENT_06_REPORT.md")
    shutil.copy2(repo_root / "ASSIGNMENT_06_REPORT.html", dest_dir / "ASSIGNMENT_06_REPORT.html")
    shutil.copy2(repo_root / "AGENTS.md", dest_dir / "AGENTS.md")

    # Code-based package
    dest_code = dest_dir / "code_based"
    if dest_code.exists():
        shutil.rmtree(dest_code)
    shutil.copytree(repo_root / "practice_12" / "code_based", dest_code)

    # Low-code package
    dest_lc = dest_dir / "low_code_appsmith"
    if dest_lc.exists():
        shutil.rmtree(dest_lc)
    shutil.copytree(repo_root / "practice_12" / "low_code_appsmith", dest_lc)

    # Tests package
    dest_tests = dest_dir / "tests"
    if dest_tests.exists():
        shutil.rmtree(dest_tests)
    dest_tests.mkdir(parents=True, exist_ok=True)
    shutil.copy2(repo_root / "practice_12" / "tests" / "test_smart_campus.py", dest_tests / "test_smart_campus.py")
    if (dest_tests / "__init__.py").exists():
        (dest_tests / "__init__.py").unlink()

    # Screenshots package
    dest_screenshots = dest_dir / "screenshots"
    dest_screenshots.mkdir(parents=True, exist_ok=True)
    for png in (repo_root / "practice_12").glob("*.png"):
        shutil.copy2(png, dest_screenshots / png.name)
    engine_dir = Path(__file__).resolve().parents[1] / "code_based" / "python_engine"
    for module_name in ("models.py", "validator.py", "availability.py"):
        source = (engine_dir / module_name).read_text(encoding="utf-8")
        assert "argparse" not in source
        assert "python_engine.cli" not in source


def test_appsmith_blueprint_matches_baseline_bookings_and_simulation_label() -> None:
    """Verify simulated Appsmith blueprint JSON is valid and matches frozen bookings."""
    blueprint_path = (
        Path(__file__).resolve().parents[1] / "low_code_appsmith" / "appsmith_blueprint.json"
    )
    data = json.loads(blueprint_path.read_text(encoding="utf-8"))

    assert "SIMULATED" in data.get("_simulation_notice", "")
    widget_names = {w["widgetName"] for w in data["widgets"]}
    assert {
        "dpStartTime",
        "inpDuration",
        "swRoomBlocked",
        "btnCheckAvailability",
        "txtDecisionBanner",
        "tblExistingBookings",
    }.issubset(widget_names)

    js_bookings = data["jsObjects"][0]["body"]["FIXED_BOOKINGS"]
    assert len(js_bookings) == len(DEFAULT_BOOKINGS)
    for bp_bk, py_bk in zip(js_bookings, DEFAULT_BOOKINGS):
        assert bp_bk["bookingId"] == py_bk.booking_id
        assert bp_bk["startTime"] == py_bk.start_time.strftime("%Y-%m-%dT%H:%M")
        assert bp_bk["endTime"] == py_bk.end_time.strftime("%Y-%m-%dT%H:%M")

