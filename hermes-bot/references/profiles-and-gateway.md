# Hermes Profiles & Multiplexed Gateway Playbook

## 1. Creating Specialized Profiles (`--clone` Gotchas)
Hermes supports isolated profiles under `~/.hermes/profiles/<name>/` (each with its own `config.yaml`, `.env`, `SOUL.md`, `skills/`, `state.db`, and `cron/`).

```bash
hermes profile create <name> --clone \
  --description "One-sentence charter for this bot"
```

### Mandatory Post-`--clone` Checklist
`--clone` intentionally strips messaging channels so two gateways never fight over one bot token. After cloning, you **must**:

1. **Re-enable the platform in `profiles/<name>/config.yaml`** (otherwise the multiplexed gateway silently skips the profile's Telegram adapter):
   ```yaml
   platforms:
     telegram:
       enabled: true
   ```
2. **Write `profiles/<name>/.env` (`chmod 600`)** with the new `TELEGRAM_BOT_TOKEN`, `TELEGRAM_ALLOWED_USERS`, and `TELEGRAM_HOME_CHANNEL`.
3. **Symlink `scripts/`** so `hermes -p <name> cron --script <file>` resolves without duplicating code:
   ```bash
   rm -rf ~/.hermes/profiles/<name>/scripts
   ln -s ~/.hermes/scripts ~/.hermes/profiles/<name>/scripts
   ```
4. **Tailor `profiles/<name>/SOUL.md`** with a focused Role Charter and Turn-1 script shortcuts (see [performance-and-crons.md](performance-and-crons.md)).

---

## 2. Pruning Cloned Skills & Preventing Re-Seeding
`--clone` copies all 80+ bundled skills from `default`, bloating both the system prompt and Telegram's `/commands` menu.

1. **Reversibly move** unused skill directories into `skills.disabled/` (never delete; keep hidden dotfiles like `.bundled_manifest` intact so `hermes update` does not treat the profile as uninitialized):
   ```bash
   mkdir -p ~/.hermes/profiles/<name>/skills.disabled
   for d in ~/.hermes/profiles/<name>/skills/*; do
     name=$(basename "$d")
     case "$name" in
       keep_skill_1|keep_skill_2) ;;
       *) mv "$d" ~/.hermes/profiles/<name>/skills.disabled/ ;;
     esac
   done
   ```
2. Drop the opt-out marker file so `hermes update` does **not** re-seed bundled skills into that profile:
   ```bash
   cat > ~/.hermes/profiles/<name>/.no-bundled-skills <<'EOF'
   This profile opted out of bundled-skill seeding.
   Delete this file to re-enable sync on the next `hermes update`.
   EOF
   ```
3. Restart the gateway and send **`/new`** in active Telegram chats so warm sessions drop stale skill paths from conversation context.

---

## 3. Enabling the Single Multiplexed Host Gateway
Hermes converges all profiles onto **one host gateway process** (per-profile gateways are deprecated):

```bash
hermes gateway migrate --multiplex --dry-run
# Confirm no duplicate bot tokens or port blockers, then apply:
hermes gateway migrate --multiplex -y
hermes gateway list
```

Expected output — all profiles served by the **same PID**:
```text
Gateways:
  ✓ default (current)        — PID <pid>
  ✓ <profile_a>              — PID <pid>
  ✓ <profile_b>              — PID <pid>
```

---

## 4. Restarting Cleanly (Supervised vs. Detached)
- **Under a service manager (`systemd`, `launchd`, Windows `shawl`)**: `hermes gateway restart` restarts cleanly.
- **Detached process (no service manager)**: `hermes gateway restart` may leave the old PID running. Stop and relaunch detached with closed stdio FDs (otherwise SSH sessions hang waiting on inherited stdout/stderr):
  ```python
  import subprocess, time
  subprocess.run(["hermes", "gateway", "stop"], check=False)
  time.sleep(2)
  subprocess.Popen(
      ["hermes", "gateway", "run", "--replace"],
      stdin=subprocess.DEVNULL,
      stdout=subprocess.DEVNULL,
      stderr=subprocess.DEVNULL,
      start_new_session=True,
  )
  ```
- **Linux non-interactive SSH tip**: `nohup hermes gateway run --replace &` can still be killed when the SSH session closes; wrap it in `setsid` (`setsid ~/.local/bin/hermes gateway run --replace >> ~/.hermes/logs/gateway.log 2>&1 </dev/null &`) so the new PID detaches cleanly.
- **Linux `sudo -u <service_user>` tip**: always pass `-H` (`sudo -u hermes -H ...`) so `HOME` resolves to the service user's home rather than the caller's home.

---

## 5. Zero-Patch "Back Online" Greeting on Every Restart / Reboot
Hermes natively sends `♻️ Gateway online — Hermes is back and ready.` on boot **only** when `.restart_pending.json` exists in `HERMES_HOME` (which Hermes writes on in-chat `/restart`, but **not** on `SIGTERM` / `gateway run --replace` / Windows `Restart-Service` / host reboots).

To get the online greeting on **every** restart without patching upstream `hermes-agent` (100% survives `hermes update`), seed `.restart_pending.json` once per gateway boot inside any enabled plugin's `register(ctx)`:

```python
import json, os, time
from pathlib import Path

_ONLINE_GREETING_SEEDED = False

def _seed_online_greeting(hermes_home: Path | None = None) -> bool:
    global _ONLINE_GREETING_SEEDED
    if _ONLINE_GREETING_SEEDED or os.environ.get("_HERMES_GATEWAY") != "1":
        return False
    _ONLINE_GREETING_SEEDED = True
    home = hermes_home or Path(os.environ.get("HERMES_HOME") or Path(__file__).resolve().parents[2])
    if (home / ".restart_notify.json").exists() or (home / ".restart_pending.json").exists():
        return False
    tmp = home / f".restart_pending.{os.getpid()}.tmp"
    tmp.write_text(json.dumps({"requested_at": time.time(), "via_service": False, "detached": True}), encoding="utf-8")
    os.replace(tmp, home / ".restart_pending.json")
    return True
```

Because `register(ctx)` runs during `_start_recover_previous_run()` (before `_start_finish_wiring()` checks `_planned_restart_notification_pending()`), Hermes's own boot loop delivers the greeting to every configured `home_channel` and unlinks `.restart_pending.json` automatically.

---

## 6. Migrating Cron Jobs Between Profiles
1. Create jobs in the target profile:
   ```bash
   hermes -p <profile> cron create "<cron_expr>" \
     --name <job_name> --script <script.py> --no-agent --deliver telegram
   ```
2. Test-fire one job to confirm delivery lands in the new bot:
   ```bash
   hermes -p <profile> cron run <new_job_id>
   ```
3. Remove the old duplicates from `default`:
   ```bash
   hermes cron remove <old_job_id>
   ```
