---
name: rex-agy-resume
description: DEPRECATED (2026-12-30) - folded into the rex-extras skill (rex-extras/references/agy-resume.md); install rex-extras instead. Configure exact per-pane auto-resume for Antigravity CLI (agy) inside Superlogical's Rex terminal multiplexer using Rex's OSC 7577 Program Resume Protocol, a cross-platform agy lifecycle hook, and a resume.trust.agy rule in init.lua—without needing a Rex extension.
---

# Rex Auto-Resume for Antigravity CLI (`agy`)

> **Deprecated (2026-12-30): folded into [`rex-extras`](../rex-extras/SKILL.md).** The same guide now
> lives at [`rex-extras/references/agy-resume.md`](../rex-extras/references/agy-resume.md), with the
> hook at `rex-extras/scripts/agy-osc7577-hook.py`. Install `rex-extras` instead. This folder stays
> for existing installs and will be removed in 2027.W05 (week of 2027-02-01). Your copied hook in
> `~/.gemini/config/` and your `init.lua` rule keep working; nothing to change.

Superlogical's **Rex** multiplexer ships built-in resume rules for `claude`, `codex`, `gemini`, `opencode`, etc., but not `agy` yet. Using a plain `detect = true` + `agy --continue` rule breaks when two `agy` panes share the same working directory (both resume the same most-recent conversation).

Instead, this skill wires up **exact per-pane UUID resume** (`agy --conversation <uuid>` + preserved flags) using Rex's open **OSC 7577 Program Resume Protocol** and `agy`'s built-in `SessionStart` + `PreInvocation` hooks—no Rex extension required.

Works on **macOS, Linux, and Windows** with Python 3 stdlib only.

## How It Works

1. Rex injects a per-pane secret `OSC7577_TOKEN` into every terminal pane.
2. `agy` runs hooks configured in `~/.gemini/config/hooks.json`, passing `{ "conversationId": "<uuid>", ... }` on stdin and inheriting the pane's `OSC7577_TOKEN` and TTY (`CONOUT$` on Windows, `/dev/tty` on macOS/Linux).
3. `scripts/agy-osc7577-hook.py` locates that pane's `agy` process, preserves safe launch flags (`--dangerously-skip-permissions`, `--remote-control`, `--agent`, `--model`, `--effort`, `--mode`, `--project`, `--add-dir`), signs an `OSC 7577` report with `SHA-256(body + ":" + OSC7577_TOKEN)`, and writes it directly to the pane's TTY.
4. `resume.trust.agy` in Rex's `init.lua` validates the signed report against `agy --conversation <uuid>` and your allowed flags, so Rex restores each pane's exact conversation after a server restart or reboot.

## Setup (3 Steps)

### 1. Copy the hook script

Copy [`scripts/agy-osc7577-hook.py`](./scripts/agy-osc7577-hook.py) to `~/.gemini/config/agy-osc7577-hook.py`.

### 2. Register the hook in `~/.gemini/config/hooks.json`

Merge the `rex-osc7577` entry into `~/.gemini/config/hooks.json` (creating the file if it doesn't exist):

```json
{
  "rex-osc7577": {
    "SessionStart": [
      {
        "type": "command",
        "command": "python ~/.gemini/config/agy-osc7577-hook.py",
        "timeout": 10
      }
    ],
    "PreInvocation": [
      {
        "type": "command",
        "command": "python ~/.gemini/config/agy-osc7577-hook.py",
        "timeout": 10
      }
    ]
  }
}
```

- **`SessionStart`** registers new `agy` sessions immediately.
- **`PreInvocation`** catches already-running or resumed sessions on their next turn (the script debounces per `(pid, conversationId)` via a temp marker file so subsequent turns exit in <2ms).
- On macOS/Linux where `python` isn't aliased to Python 3, use `python3` in `command`.

### 3. Add the trust rule to Rex's `init.lua`

Append [`references/init.lua`](./references/init.lua) to your Rex config (`~/.config/rex/init.lua` on macOS/Linux, `%AppData%\rex\init.lua` on Windows):

```lua
rex.set("resume.trust.agy", {
  command = { "agy", "--conversation", rex.match.uuid() },
  flags = {
    ["--dangerously-skip-permissions"] = "keep",
    ["--remote-control"] = "keep",
    ["--remote-agent"] = "keep",
    ["--agent"] = { action = "keep", values = 1 },
    ["--model"] = { action = "keep", values = 1 },
    ["--effort"] = { action = "keep", values = 1 },
    ["--mode"] = { action = "keep", values = 1 },
    ["--project"] = { action = "keep", values = 1 },
    ["--add-dir"] = { action = "keep", values = 1 },
    ["--continue"] = "drop",
    ["-c"] = "drop",
    ["--conversation"] = { action = "drop", values = 1 },
    ["--resume"] = { action = "drop", values = 1 },
    ["-r"] = { action = "drop", values = 1 },
    ["-i"] = { action = "drop", values = 1 },
    ["--prompt-interactive"] = { action = "drop", values = 1 },
  },
})
```

*(If you don't want Rex to preserve `--dangerously-skip-permissions`, change its value from `"keep"` to `"drop"` or `false`.)*

## Verify

1. Validate and reload Rex:
   ```sh
   rex config check
   rex config reload
   ```
   Confirm `rex config check` prints `agy` under `resume rules:` with `command: agy --conversation <uuid>` and zero warnings.
2. Start (or send a message in) an interactive `agy` session inside a Rex pane, then check your Rex server log (`rex server status` prints the log path) for:
   ```text
   INFO  program resume record set ... program=agy pid=<pid>
   ```
   with **no** subsequent `program resume record not trusted` line for that PID.

> **Note:** One-shot print mode (`agy -p "..."`) is intentionally not listed in `flags`, so non-interactive print invocations won't be auto-resumed.
