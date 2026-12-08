# 30-Second Hermes Bot Troubleshooting

When a Hermes bot is **silent**, **slow**, or **replying in the wrong chat**, run these checks in order.

---

## 1. Is the Multiplexed Gateway Serving Every Profile?
```bash
hermes gateway list
cat ~/.hermes/gateway_state.json
```
Check:
- `gateway_state`: `"running"`
- `served_profiles`: includes `"default"` plus every secondary profile
- `platforms.<profile>:telegram.state`: `"connected"` (and `error_message: null`)
- **If a profile is missing**: verify `platforms.telegram.enabled: true` exists in `profiles/<name>/config.yaml` and `TELEGRAM_BOT_TOKEN` is set in `profiles/<name>/.env`.

---

## 2. Did the Message Arrive, and How Long Did It Take?
Tail the profile's own gateway log (secondary profiles write under `profiles/<name>/logs/gateway.log`):
```bash
tail -n 40 ~/.hermes/profiles/<profile>/logs/gateway.log
```
Look for the paired markers:
```text
inbound message: platform=telegram user=... chat=... msg='...'
response ready: platform=telegram chat=... time=461.9s api_calls=10 response=274 chars
[Telegram] Sending response (274 chars) to ...
```
- **No `inbound message:`** → Bot token mismatch, wrong `TELEGRAM_ALLOWED_USERS`, user never tapped `/start`, or network/polling stall.
- **`inbound message:` present, no `response ready:` yet** → Model/tool turn still running (check `api_calls` once it finishes, or inspect `state.db` live).
- **`api_calls > 3` on a routine ask** → Missing Turn-1 script shortcut, broken shell path, or stale `SOUL.md` (see [performance-and-crons.md](performance-and-crons.md)).

---

## 3. Inspect the Exact Tool-Call Trajectory (`state.db`)
```bash
python3 - <<'PY'
import sqlite3, os
db = os.path.expanduser("~/.hermes/profiles/<profile>/state.db")
con = sqlite3.connect(db)
for role, content, tool in reversed(con.execute(
    "SELECT role, substr(content, 1, 140), tool_name FROM messages ORDER BY id DESC LIMIT 12"
).fetchall()):
    print(f"{role:10s} | {str(tool):14s} | {content!r}")
PY
```
Look immediately for:
- Repeated `search` / `read_file` loops → add a Turn-1 script shortcut to `SOUL.md`.
- Failed shell commands (e.g., POSIX `/c/...` path in Windows PowerShell, missing venv binary) → fix the command path in `SOUL.md` / `AGENTS.md`.
- Repeated calls to the wrong bot token → inspect direct Bot API scripts for hardcoded `~/.hermes/.env` reads (see [telegram.md](telegram.md) §5).

---

## 4. Check Cron Health & Last Failures
```bash
hermes -p <profile> cron list
```
Check `Last run`, `last_status`, and `last_failure` (or inspect `~/.hermes/profiles/<profile>/cron/jobs.json`). Common causes:
- **`Script not found`**: `profiles/<profile>/scripts` was not symlinked to `~/.hermes/scripts`.
- **`ModuleNotFoundError`**: Script invoked system `python3` instead of Hermes's venv Python (`~/.hermes/hermes-agent/venv/bin/python3`).
- **Delivered to `default` bot instead of `<profile>` bot**: Script reads `~/.hermes/.env` directly instead of honoring `os.environ["TELEGRAM_BOT_TOKEN"]` / `HERMES_HOME`.

---

## 5. Run the Automated Auditor
```bash
python3 scripts/audit_hermes.py --hermes-home ~/.hermes
```
Flags missing `TELEGRAM_ALLOWED_USERS`, open `GATEWAY_ALLOW_ALL_USERS`, missing `.no-bundled-skills` markers, bloated skill counts (`>15` on secondary profiles), and recent slow turns (`>60s` or `>3` API calls) — **without ever printing any secret or token value**.
