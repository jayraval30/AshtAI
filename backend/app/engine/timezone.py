"""
Timezone conversion for birth time input.

Converts a local civil date + time + IANA zone name to UTC.  Detects and
reports ambiguous (DST fold) and non-existent (DST gap) local times instead
of silently guessing.  Also handles India Wartime 1942-09-01 to 1945-10-15
(UTC+06:30 instead of UTC+05:30).

Returns
-------
tuple[datetime, timedelta, list[str]]
    (utc_datetime, utc_offset_used, warnings)
"""
from __future__ import annotations

import datetime
from typing import NamedTuple
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

__all__ = ["LocalTimeResult", "local_to_utc"]

# India Wartime (Indian War Time, IWT): UTC+06:30
_IWT_START = datetime.datetime(1942, 9, 1, 0, 0, 0)
_IWT_END = datetime.datetime(1945, 10, 15, 0, 0, 0)
_IST_ZONES = frozenset({"Asia/Kolkata", "Asia/Calcutta", "IST"})


class LocalTimeResult(NamedTuple):
    """Result of a local-to-UTC conversion."""

    utc: datetime.datetime
    """UTC datetime (timezone-aware, tzinfo=UTC)."""

    utc_offset: datetime.timedelta
    """The UTC offset that was applied (positive = east of UTC)."""

    warnings: list[str]
    """Non-empty when the local time was ambiguous, non-existent, or
    subject to a historical override."""


def local_to_utc(
    date_str: str,
    time_str: str,
    tz_name: str = "Asia/Kolkata",
) -> LocalTimeResult:
    """Convert a local civil date and time to UTC.

    Parameters
    ----------
    date_str:
        ISO date string ``"YYYY-MM-DD"``.
    time_str:
        Time string ``"HH:MM"`` or ``"HH:MM:SS"``.
    tz_name:
        IANA timezone name, default ``"Asia/Kolkata"``.

    Returns
    -------
    LocalTimeResult
        Named tuple with ``utc``, ``utc_offset``, and ``warnings``.

    Raises
    ------
    ValueError
        If the date/time strings cannot be parsed or the timezone is unknown.
    """
    warnings: list[str] = []

    # Parse the naive local datetime
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
        try:
            naive = datetime.datetime.strptime(f"{date_str} {time_str}", fmt)
            break
        except ValueError:
            continue
    else:
        raise ValueError(f"Cannot parse date/time: date={date_str!r} time={time_str!r}")

    # ------------------------------------------------------------------ #
    # Historical India Wartime override (hard-coded; IANA data has IST    #
    # for all of history, so we must apply the override manually)          #
    # ------------------------------------------------------------------ #
    if tz_name in _IST_ZONES and _IWT_START <= naive < _IWT_END:
        iwt_offset = datetime.timedelta(hours=6, minutes=30)
        utc = naive.replace(tzinfo=datetime.timezone.utc) - iwt_offset
        warnings.append(
            "India Wartime (IWT, UTC+06:30) applied for the period 1942-09-01 "
            "to 1945-10-15.  Standard IST (UTC+05:30) would give a different result."
        )
        return LocalTimeResult(utc=utc, utc_offset=iwt_offset, warnings=warnings)

    # ------------------------------------------------------------------ #
    # Standard zoneinfo conversion with fold/gap detection                #
    # ------------------------------------------------------------------ #
    try:
        tz = ZoneInfo(tz_name)
    except ZoneInfoNotFoundError as exc:
        raise ValueError(f"Unknown timezone: {tz_name!r}") from exc

    # Attach timezone WITHOUT fold disambiguation first
    aware_fold0 = naive.replace(tzinfo=tz, fold=0)
    aware_fold1 = naive.replace(tzinfo=tz, fold=1)

    offset0 = aware_fold0.utcoffset()
    offset1 = aware_fold1.utcoffset()

    if offset0 is None or offset1 is None:
        # This is theoretically impossible for valid IANA zones, but guard anyway.
        raise ValueError(f"Timezone {tz_name!r} returned None offset.")

    utc0 = aware_fold0.astimezone(datetime.timezone.utc)
    utc1 = aware_fold1.astimezone(datetime.timezone.utc)

    if utc0 == utc1:
        # Unambiguous — normal case
        return LocalTimeResult(utc=utc0, utc_offset=offset0, warnings=warnings)

    if utc0 < utc1:
        # DST gap (non-existent local time): utc0 < utc1 means fold=0 gives earlier UTC
        # For a gap the two folds map to different UTC times (gap means local time skipped).
        # We use fold=0 (first wall-clock occurrence) and warn.
        warnings.append(
            f"Local time {date_str} {time_str} in zone {tz_name!r} is in a "
            "DST spring-forward gap and does not exist on the local clock.  "
            "The pre-transition offset was used (fold=0).  Verify the birth record."
        )
        return LocalTimeResult(utc=utc0, utc_offset=offset0, warnings=warnings)

    # DST fold (ambiguous local time): utc0 > utc1 means fold=1 is earlier UTC
    # The local time occurs twice (fall-back).  We use fold=0 (first occurrence, DST on).
    warnings.append(
        f"Local time {date_str} {time_str} in zone {tz_name!r} is ambiguous "
        "because of a DST clock set-back.  The first occurrence (DST active, "
        "fold=0) was used.  Verify the birth record."
    )
    return LocalTimeResult(utc=utc0, utc_offset=offset0, warnings=warnings)
