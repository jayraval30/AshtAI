-- V3: Timeline and Dasha Periods
CREATE TABLE IF NOT EXISTS dasha_periods (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    chart_snapshot_id UUID NOT NULL REFERENCES chart_snapshots(id) ON DELETE CASCADE,
    level INT NOT NULL,
    planet VARCHAR(50) NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL
);

CREATE TABLE IF NOT EXISTS timeline_entries (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    profile_id UUID NOT NULL REFERENCES birth_profiles(id) ON DELETE CASCADE,
    entry_date DATE NOT NULL,
    event_type VARCHAR(100) NOT NULL,
    interpretation TEXT NOT NULL,
    rule_ids TEXT[] NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_dasha_periods_snapshot ON dasha_periods(chart_snapshot_id);
CREATE INDEX IF NOT EXISTS idx_timeline_entries_profile_date ON timeline_entries(profile_id, entry_date);
