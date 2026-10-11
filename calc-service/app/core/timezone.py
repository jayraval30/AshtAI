"""
Timezone and historical Indian time rules converter.
Handles historical Indian Standard Time changes (e.g. War Time 1942-1945 +6.5 hrs, pre-1906 local times).
"""
import datetime
import pytz

# TODO: Add explicit historical Indian local mean time (LMT) table prior to 1906

def convert_to_utc(date_str: str, time_str: str, tz_name: str) -> datetime.datetime:
    """
    Converts local date and time string to UTC datetime applying IANA rules and historical offsets.
    """
    # TODO: Verify against historical India wartime offsets
    local_tz = pytz.timezone(tz_name)
    naive_dt = datetime.datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M:%S")
    local_dt = local_tz.localize(naive_dt)
    return local_dt.astimezone(pytz.UTC)
