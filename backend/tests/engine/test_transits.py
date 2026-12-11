"""
Unit tests for Gochara transits and deterministic transit factors (app.engine.transits).
"""
from __future__ import annotations

import datetime

from app.engine.schemas.chart import ChartInput
from app.engine.transits import compute_transit_factors, positions_on
from app.services.chart_service import compute_chart


def test_positions_on_and_transit_factors():
    natal = compute_chart(
        ChartInput(
            name="Natal",
            date="1995-08-15",
            time="10:30",
            lat=23.0225,
            lon=72.5714,
            tz="Asia/Kolkata",
        )
    ).model_dump(mode="json")

    target = datetime.date(2026, 12, 11)
    pos = positions_on(
        target,
        natal_asc_sign_index=natal["ascendant"]["sign_index"],
        natal_moon_sign_index=natal["planets"]["Moon"]["sign_index"],
    )
    assert len(pos["planets"]) == 9
    assert set(pos["house_from_natal_asc"].keys()) == set(pos["planets"].keys())
    assert set(pos["house_from_natal_moon"].keys()) == set(pos["planets"].keys())

    tf = compute_transit_factors(target, natal)
    assert tf["date"] == "2026-12-11"
    assert len(tf["transits"]) == 9
    for pname, tdata in tf["transits"].items():
        assert 1 <= tdata["house_from_moon"] <= 12
        assert 1 <= tdata["house_from_lagna"] <= 12
        assert f"transit_{pname.lower()}_moon_h{tdata['house_from_moon']}_lagna_h{tdata['house_from_lagna']}" in tf["factors"]
    assert tf["transits"]["Rahu"]["retrograde"] is False
    assert tf["transits"]["Ketu"]["retrograde"] is False
