---
name: hermes-bot
description: Build, harden, optimize, and troubleshoot Hermes Agent bots (multi-profile multiplexed gateways, Telegram bot management, skill/menu pruning, Turn-1 SOUL.md fast paths, deterministic cron design, and state.db latency triage). Use when creating or splitting Hermes bots, rotating bot tokens, locking down allowlists, shrinking noisy command menus, fixing slow multi-turn local-LLM bot replies, or diagnosing silent/stalled Hermes gateways.
---

# Hermes Bot Operations (`hermes-bot`)

Production playbook for building, hardening, optimizing, and troubleshooting **Nous Research Hermes Agent** bots across Linux and Windows hosts.

## Reference Map (Load Only What You Need)

| Task | Reference |
| :--- | :--- |
| Splitting bots vs. Forum Topics, BotFather rotation, single-user lockdown, `command_menu` capping, zero-token plugin slash commands (`ctx.register_command`), multi-profile `.env` script hygiene | [references/telegram.md](references/telegram.md) |
| `hermes profile create --clone` gotchas, `scripts/` symlinks, reversible `skills.disabled/` pruning & `.no-bundled-skills`, `gateway migrate --multiplex`, `setsid` restarts & zero-patch online greeting | [references/profiles-and-gateway.md](references/profiles-and-gateway.md) |
| Fixing 5–20 turn slow replies on local LLMs, Turn-1 `SOUL.md` shortcuts, `<1s` deterministic CLI reflexes, `--no-agent` vs. overnight batch crons, model tiering | [references/performance-and-crons.md](references/performance-and-crons.md) |
| 30-second triage for silent/slow bots (`gateway_state.json`, `gateway.log`, `state.db` tool-call trajectory, `>3` turn scorecard) | [references/troubleshooting.md](references/troubleshooting.md) |
| Automated read-only health, security, skill-bloat & latency audit | [scripts/audit_hermes.py](scripts/audit_hermes.py) |

---

## Core Lifecycle

### 1. Build (One Host Gateway, Multiple Isolated Profiles)
- **Topology rule**:
  - **2–4 distinct urgency/persona lanes** (e.g., Ops, Finance, Study) → dedicated bots backed by separate Hermes profiles served by **one multiplexed host gateway** (`hermes gateway migrate --multiplex`). Zero duplicate OS users or services.
  - **5+ micro-channels** → one Telegram Supergroup with Forum Topics.
- **Never trust `--clone` alone**: `hermes profile create <name> --clone` strips `platforms:` from `config.yaml` and strips bot tokens/allowlists from `.env`. Always re-enable `platforms.telegram.enabled: true`, wire `.env` (`chmod 600`), symlink `scripts/`, and verify `hermes gateway list` shows all profiles on the same PID.
- See [references/profiles-and-gateway.md](references/profiles-and-gateway.md).

### 2. Harden (Zero-Chat Secrets, Lockdown & Minimal Surface)
- **Never paste exposed tokens into chat**: revoke immediately in `@BotFather` (`/mybots` → API Token → Revoke), store in a secret manager, and inject in-memory directly into `chmod 600` `.env` files.
- **Lock down to owner**: verify `TELEGRAM_ALLOWED_USERS=<your_user_id>`, `GATEWAY_ALLOW_ALL_USERS` unset/false, `pairing/` empty, and BotFather `Allow Groups? → Off`.
- **Prune cloned bloat**: remove unused bundled skills from specialized profiles, write `.no-bundled-skills` so `hermes update` does not re-seed 80+ skills, and cap `platforms.telegram.extra.command_menu` (`max_commands: 6`).
- See [references/telegram.md](references/telegram.md).

### 3. Optimize (Turn 10–19 Turns Into 1 Turn)
- **Root cause of slow bots**: letting a local 30B–35B thinking model run multi-turn exploratory tool loops for deterministic reflexes.
- **Fix**:
  1. Give every repeated bot action a deterministic `<1s` CLI flag (skipping heavy hydration).
  2. Put a **"Fast Script Shortcuts (Run Directly on Turn 1 — Do Not Explore First)"** block in `SOUL.md` / `AGENTS.md` with exact paths and OS-native shell rules.
  3. Sync/symlink updated `SOUL.md`/`SKILL.md` into the live profile **and** send `/new` in chat so warm sessions pick it up.
  4. Keep morning scheduled briefs compact and `--no-agent`; offload heavy multi-source LLM synthesis to overnight local-model batch runs.
- See [references/performance-and-crons.md](references/performance-and-crons.md).

### 4. Triage & Maintain (30-Second Audit)
Run the bundled read-only auditor on the Hermes host:
```bash
python3 scripts/audit_hermes.py --hermes-home ~/.hermes
```
When a routine request takes **`> 3` tool calls** in `state.db` or `gateway.log`, treat it as a bug: add a deterministic CLI shortcut, pin it in `SOUL.md`, sync, and re-test after `/new`. See [references/troubleshooting.md](references/troubleshooting.md).
