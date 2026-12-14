CREATE TABLE IF NOT EXISTS set_location_plans (
    plan_id TEXT PRIMARY KEY NOT NULL,
    created_at INTEGER NOT NULL,
    applied_at INTEGER,
    changes_json TEXT NOT NULL
);
