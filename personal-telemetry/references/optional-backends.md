# Optional Backends & Connectors Reference

The core `personal-telemetry` workflow runs locally with **SQLite + Markdown CLI reports** (`scripts/telemetry.py`). Add any of the optional layers below only if you want them.

---

## 1. Optional Time Tracking — Toggl Track v9

If you already log time in Toggl (even if you later sync Toggl into another timesheet tool like Jira/Tempo), use **Toggl as your single source of truth** so mid-week data is live and there is zero double-counting.

- **Endpoint:** `GET https://api.track.toggl.com/api/v9/me/time_entries?start_date=YYYY-MM-DD&end_date=YYYY-MM-DD` (HTTP Basic auth: `<TOGGL_API_TOKEN>:api_token`).
- **Privacy rule:** Store only `entry_id`, `domain`, `project_key` (project name/key), `started_at`, `ended_at`, `duration_sec` — drop free-text entry descriptions.
- **Active Hours Heatmap:** Toggl `started_at` timestamps + Git `committed_at` timestamps form a clean, human-only activity heatmap without needing OS-level screen trackers.

---

## 2. Optional Wellness — Google Health API v4 (Fitbit Successor)

Google retired the legacy `dev.fitbit.com/apps` portal in favor of **Google Health API v4** (`health.googleapis.com/v4`) using standard Google Cloud OAuth 2.0.

### Setup Summary
1. Enable `health.googleapis.com` in a personal GCP project.
2. Add read-only scopes on the OAuth Consent Screen:
   - `https://www.googleapis.com/auth/googlehealth.sleep.readonly`
   - `https://www.googleapis.com/auth/googlehealth.health_metrics_and_measurements.readonly`
   - `https://www.googleapis.com/auth/googlehealth.activity_and_fitness.readonly`
3. Create a **Desktop app** OAuth 2.0 Client ID.

### Known API Gotchas (Verified Live)
- **`403 DISALLOWED_OAUTH_SCOPES`:** **Do NOT pass `include_granted_scopes=true`** in the OAuth authorization URL if the same GCP project already has other scopes (e.g., Gmail/Drive) granted. `health.googleapis.com` strictly rejects any token carrying non-Health scopes.
- **`steps:dailyRollUp` payload schema:** The `POST /v4/users/me/dataTypes/steps/dataPoints:dailyRollUp` body expects nested `range.start` and `range.end` objects (`{"date": {"year", "month", "day"}, "time": {"hours": 0, "minutes": 0, "seconds": 0, "nanos": 0}}`), not flat `civilStartTime`/`civilEndTime`.
- **Sleep Score:** Proprietary Fitbit Sleep Score is restricted to the mobile app. Compute deterministic `sleep_efficiency_pct = round(100.0 * minutes_asleep / minutes_in_sleep_period, 1)` from the raw `summary` fields alongside Deep / REM / Light / Awake stage minutes.
- **Sync Lag & Chunking:** Chunk backfills into ≤60-day windows (API caps at 90 days per request) and run a twice-daily 7-day rolling upsert to heal late wearable phone syncs.

---

## 3. Optional Postgres + Grafana Stack

If you prefer visual time-series dashboards over CLI Markdown reports:

### Pipe JSONL into Postgres
`scripts/telemetry.py scan-git --format jsonl` emits newline-delimited JSON (`{"table": "git_activity", "row": {...}}`) that can be piped into a loopback-only Postgres database over SSH or locally.

### Recommended Tables
- `git_activity(repo, commit_sha, committed_at, domain, project_key, author_email, is_pr_merge, code_added, code_deleted, tests_added, tests_deleted, docs_added, docs_deleted, skills_added, skills_deleted)` — `PRIMARY KEY (repo, commit_sha)`
- `time_entries(entry_id, source, domain, project_key, started_at, ended_at, duration_sec)` — `PRIMARY KEY (entry_id)`
- `wellness_daily(day, sleep_minutes, in_bed_minutes, sleep_efficiency_pct, deep_minutes, rem_minutes, light_minutes, awake_minutes, rhr_bpm, hrv_ms, steps)` — `PRIMARY KEY (day)`

### Dashboard Tips
- **Top-bar variables:** Multi-select `domain` (`All | Work | Projects | Systems`) + boolean toggles (`show_code`, `show_tests`, `show_docs`, `show_skills`).
- **Hour formatting:** Use a custom suffix (` h`) instead of Grafana's built-in `h` unit so weekly/monthly totals >24h render as `42.5 h` rather than `1.8 days`.
- **Backup:** Include your observability database in your nightly `pg_dump` / `restic` backup pipeline.
