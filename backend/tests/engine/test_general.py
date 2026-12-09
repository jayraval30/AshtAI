"""
Miscellaneous engine tests.

8. Determinism: same input → identical output.
9. Polar latitude raises readable error (also in test_houses.py).
"""
from __future__ import annotations

import pytest

from app.engine.schemas.chart import ChartInput
from app.services.chart_service import compute_chart

_SAMPLE_INPUT = ChartInput(
    name="Test",
    date="1995-08-15",
    time="10:30",
    place="Ahmedabad",
    lat=23.0225,
    lon=72.5714,
    tz="Asia/Kolkata",
    birth_time_accuracy="exact",
)


# ---------------------------------------------------------------------------
# Test 8: Determinism
# ---------------------------------------------------------------------------

def test_deterministic_output() -> None:
    """Running compute_chart twice with the same input must give identical output."""
    result1 = compute_chart(_SAMPLE_INPUT)
    result2 = compute_chart(_SAMPLE_INPUT)

    # Compare via JSON to catch any floating-point non-determinism
    assert result1.model_dump_json() == result2.model_dump_json(), (
        "compute_chart produced different results on two identical calls"
    )


# ---------------------------------------------------------------------------
# Test 9: Polar latitude
# ---------------------------------------------------------------------------

def test_polar_latitude_raises_readable_error() -> None:
    """latitude=80 must raise ValueError with a clear message mentioning polar."""
    polar_input = ChartInput(
        name="Polar test",
        date="2000-01-01",
        time="12:00",
        lat=80.0,
        lon=0.0,
        tz="UTC",
        birth_time_accuracy="exact",
    )
    with pytest.raises(ValueError) as exc_info:
        compute_chart(polar_input)
    assert "polar" in str(exc_info.value).lower(), (
        f"Expected 'polar' in error message, got: {exc_info.value}"
    )
