"""
Calculation engine configuration.

Frozen dataclass ``CalcSettings`` carries every parameter that affects the
calculation result. Defaults match the project golden rules: Lahiri ayanamsa,
whole-sign houses, mean node, Vimshottari dasha, 365.25-day year, Moshier
built-in ephemeris.

``settings_id()`` returns a stable pipe-delimited string stored with every
chart snapshot so results are always reproducible.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Literal

from app.engine.version import ENGINE_VERSION

__all__ = ["CalcSettings", "DEFAULT_SETTINGS", "ENGINE_VERSION"]

AyanamsaType = Literal["lahiri", "raman", "krishnamurti"]
HouseSystemType = Literal["whole_sign", "placidus", "equal"]
NodeType = Literal["mean", "true"]
DashaSystemType = Literal["vimshottari"]
EphemerisModeType = Literal["moshier", "swiss_files"]


@dataclass(frozen=True)
class CalcSettings:
    """Immutable calculation settings.

    Parameters
    ----------
    ayanamsa:
        Precession correction model. Default "lahiri" (Chitrapaksha).
    house_system:
        Cusp algorithm. Default "whole_sign".
    node_type:
        "mean" Rahu (default) or "true" (osculating) node.
    dasha_system:
        Period system. Currently only "vimshottari" is implemented.
    dasha_year_days:
        Number of days in one dasha year. Default 365.25.
    ephemeris_mode:
        "moshier" uses the built-in approximation (no data files).
        "swiss_files" uses Swiss Ephemeris files at the EPHE_PATH directory.
    """

    ayanamsa: AyanamsaType = "lahiri"
    house_system: HouseSystemType = "whole_sign"
    node_type: NodeType = "mean"
    dasha_system: DashaSystemType = "vimshottari"
    dasha_year_days: float = 365.25
    ephemeris_mode: EphemerisModeType = "moshier"

    def __post_init__(self) -> None:
        # Switch to Swiss files when EPHE_PATH points to a real directory.
        if self.ephemeris_mode == "moshier":
            ephe_path = os.environ.get("EPHE_PATH", "")
            if ephe_path and os.path.isdir(ephe_path):
                object.__setattr__(self, "ephemeris_mode", "swiss_files")

    def settings_id(self) -> str:
        """Stable identifier, e.g. lahiri|whole_sign|mean|vimshottari|365.25|moshier"""
        return (
            f"{self.ayanamsa}|{self.house_system}|{self.node_type}|"
            f"{self.dasha_system}|{self.dasha_year_days}|{self.ephemeris_mode}"
        )

    def as_dict(self) -> dict:
        """Plain dict for JSON serialization."""
        return {
            "ayanamsa": self.ayanamsa,
            "house_system": self.house_system,
            "node_type": self.node_type,
            "dasha_system": self.dasha_system,
            "dasha_year_days": self.dasha_year_days,
            "ephemeris_mode": self.ephemeris_mode,
        }


DEFAULT_SETTINGS = CalcSettings()