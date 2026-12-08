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
`--clone` copies all 80+ bundled skills from `default`, bloating both the system prompt and `/help`.

1. Delete unused skill directories under `~/.hermes/profiles/<name>/skills/`, keeping only the 2–7 skills relevant to that bot's charter.
2. Drop the opt-out marker file so `hermes update` does **not** re-seed bundled skills into that profile:
   ```bash
   cat > ~/.hermes/profiles/<name>/.no-bundled-skills <<'EOF'
   This profile opted out of bundled-skill seeding.
   Delete this file to re-enable sync on the next `hermes update`.
   EOF
   ```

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
- **Linux `sudo -u <service_user>` tip**: always pass `-H` (`sudo -u hermes -H ...`) so `HOME` resolves to the service user's home rather than the caller's home.

---

## 5. Migrating Cron Jobs Between Profiles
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
