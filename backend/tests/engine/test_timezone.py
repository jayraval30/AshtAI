"""
Tests for timezone conversion.

7. Timezone tests:
   - Asia/Kolkata is +05:30 for modern dates.
   - Ambiguous DST local time (America/New_York 2021-03-14 02:30) produces a warning.
   - India Wartime 1942-09-15 12:00 → UTC 05:30 earlier than IST (UTC+06:30).
"""
from __future__ import annotations

import datetime

import pytest

from app.engine.timezone import local_to_utc


def test_ist_offset_modern() -> None:
    """Asia/Kolkata for a modern date should give UTC+05:30."""
    result = local_to_utc("2024-06-15", "12:00", "Asia/Kolkata")
    assert result.warnings == [], "No warnings expected for a normal IST date"
    expected_utc = datetime.datetime(2024, 6, 15, 6, 30, tzinfo=datetime.timezone.utc)
    assert result.utc == expected_utc, (
        f"Expected UTC {expected_utc}, got {result.utc}"
    )
    assert result.utc_offset == datetime.timedelta(hours=5, minutes=30)


def test_dst_gap_warning() -> None:
    """America/New_York 2021-03-14 02:30 (DST spring-forward gap) should produce a warning."""
    result = local_to_utc("2021-03-14", "02:30", "America/New_York")
    assert len(result.warnings) > 0, "Expected a DST gap/fold warning"
    # The warning message should mention 'gap' or 'spring' or 'DST'
    assert any(
        kw in result.warnings[0].lower() for kw in ("gap", "spring", "dst", "ambiguous", "exist")
    ), f"Warning text unexpected: {result.warnings[0]}"


def test_dst_fold_warning() -> None:
    """America/New_York 2021-11-07 01:30 (DST fall-back fold) should produce a warning."""
    result = local_to_utc("2021-11-07", "01:30", "America/New_York")
    assert len(result.warnings) > 0, "Expected a DST fold warning"


def test_india_wartime() -> None:
    """During India Wartime (1942-09-01 to 1945-10-15) UTC+06:30 should be applied."""
    result = local_to_utc("1943-07-01", "12:00", "Asia/Kolkata")
    assert len(result.warnings) > 0
    assert any("wartime" in w.lower() or "IWT" in w or "06:30" in w for w in result.warnings), (
        f"Expected India Wartime warning, got: {result.warnings}"
    )
    # 12:00 IWT(UTC+6:30) = 05:30 UTC
    expected_utc = datetime.datetime(1943, 7, 1, 5, 30, tzinfo=datetime.timezone.utc)
    assert result.utc == expected_utc


def test_unknown_timezone_raises() -> None:
    """An unrecognised timezone name should raise ValueError."""
    with pytest.raises(ValueError, match="Unknown timezone"):
        local_to_utc("2024-01-01", "12:00", "NotATimezone/Fake")


def test_invalid_date_raises() -> None:
    """An unparseable date should raise ValueError."""
    with pytest.raises(ValueError):
        local_to_utc("not-a-date", "12:00", "Asia/Kolkata")
