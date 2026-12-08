# Telegram Bot Management for Hermes Agent

## 1. Dedicated Bots vs. Forum Topic Supergroup

| Criterion | Dedicated Bots (1 Profile = 1 Bot, 1 Multiplexed Gateway) | 1 Telegram Supergroup with Forum Topics |
| :--- | :--- | :--- |
| **Best for** | **2–4** distinct urgency/persona lanes (e.g., Ops, Finance, Tutor) | **5–10+** fine-grained channels |
| **Mobile UX** | Top-level pinnable chats, distinct avatars, zero extra taps | 1 extra tap (open group → pick topic), compact chat list |
| **Persona & Memory** | Native isolation (`SOUL.md`, `state.db`, `cron/`) per profile | Requires per-topic routing; easier for context to bleed |
| **Interactive scripts & voice** | Clean 1-on-1 DM (no group privacy quirks or `message_thread_id` plumbing) | Scripts using direct Bot API must pass `message_thread_id`; group privacy must be off |
| **Secrets overhead** | 1 `@BotFather` token per bot | 1 token total |

---

## 2. Token Hygiene & Zero-Chat Rotation
If a bot token is ever accidentally exposed:
1. **Rotate first — never paste exposed tokens into AI chat or transcripts.**
2. In Telegram `@BotFather`: `/mybots` → select bot → **API Token** → **Revoke current token** (instantly invalidates the old token and issues a fresh one while preserving username and chat history).
3. Save the fresh token into your secret manager (Bitwarden Secrets Manager, 1Password, Vault, etc.) and pull it in-memory on the host directly into `~/.hermes/profiles/<name>/.env` with `chmod 600` (never echo token values to stdout/logs).
4. Open a DM with every newly created bot and tap **Start** — Telegram blocks bots from initiating DMs until the user sends `/start`.

---

## 3. Single-User Lockdown Checklist
Verify all four controls on every profile (`default` and `profiles/<name>`):
- `.env`: `TELEGRAM_ALLOWED_USERS=<your_numeric_user_id>`
- `.env`: `TELEGRAM_HOME_CHANNEL=<your_numeric_chat_id>`
- `.env`: `GATEWAY_ALLOW_ALL_USERS` is **unset** or `false`
- `pairing/` directory is empty (no unintended paired accounts)
- **Optional belt-and-suspenders in `@BotFather`**: `/mybots` → select bot → **Bot Settings** → **Allow Groups?** → **Turn groups off**.

---

## 4. Capping the Telegram `/` Command Menu
By default Hermes registers up to 60 commands in Telegram's `/` popup menu. Cap and prioritize it per profile in `config.yaml`:

```yaml
platforms:
  telegram:
    enabled: true
    extra:
      command_menu:
        max_commands: 6
        priority: [new, status, stop, help]
```

> Telegram clients cache the `/` menu briefly on mobile — close and reopen the chat after restarting the gateway to see the updated menu.

---

## 5. Multi-Profile `.env` Gotcha in Direct-Send Scripts
Scripts invoked by `hermes -p <profile> cron` or interactive tool calls that post directly to `https://api.telegram.org/bot<token>/sendMessage` often contain a subtle bug:

```python
# BAD: unconditionally overwrites the profile's env var with default's .env!
bot_token = os.environ.get("TELEGRAM_BOT_TOKEN")
if os.path.exists("/path/to/.hermes/.env"):
    # ... overwrites bot_token with default bot!
```

**Always resolve `os.environ` first, then `HERMES_HOME/.env`, and only fill missing values:**

```python
def load_telegram_credentials():
    bot_token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TELEGRAM_HOME_CHANNEL")
    if bot_token and chat_id:
        return bot_token, chat_id
    hermes_home = os.environ.get("HERMES_HOME", os.path.expanduser("~/.hermes"))
    env_file = os.path.join(hermes_home, ".env")
    if os.path.exists(env_file):
        with open(env_file, "r", encoding="utf-8") as f:
            for line in f:
                s = line.strip()
                if not bot_token and s.startswith("TELEGRAM_BOT_TOKEN="):
                    bot_token = s.split("=", 1)[1].strip()
                elif not chat_id and s.startswith("TELEGRAM_HOME_CHANNEL="):
                    chat_id = s.split("=", 1)[1].strip()
    return bot_token, chat_id
```
