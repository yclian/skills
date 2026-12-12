# Performance Optimization & Cron Architecture

## 1. The #1 Latency Trap: Exploratory Multi-Turn Loops on Local LLMs
When a Hermes bot runs on a local 30B–35B thinking model (e.g. `Qwen` with `reasoning_effort: medium`), each tool-call turn takes **~20–45 seconds**.
- A routine chat request that wanders through **10–19 tool calls** (searching files, reading source code, retrying a bad path, curling an API) turns into a **3–8 minute wait**.
- **Rule**: Automate reflexes. Every repeated bot action must be a **1-call deterministic CLI command** (`<1s`, skipping heavy hydration), never an open-ended search/read/edit loop.

---

## 2. Turn-1 Fast Script Shortcuts in `SOUL.md` / `AGENTS.md`
Do not rely on the model discovering scripts on its own. Add an explicit **Fast Script Shortcuts** section to each profile's `SOUL.md` (and workspace `AGENTS.md`):

```markdown
### Fast Script Shortcuts (Run Directly on Turn 1 — Do Not Explore First)
- **Check X**: `python3 ~/.hermes/scripts/check_x.py`
- **Add item**: `node /path/to/cli.mjs --add "<text>" --section "<section>"`
- **Compare A vs B**: `python3 -m mypkg.cli --compare <A> <B> --dry-run`
Rule: Execute the matching script on turn 1 and summarize its output concisely. Never read script source files or manually curl APIs for these requests.
```

### Checklist for Fast-Path CLI Scripts
- **Sub-second execution**: For write/append commands (e.g. `--add`, `--apply`), skip slow API hydration (Jira, Calendar, external REST calls) unless explicitly requested.
- **Idempotent & unambiguous targeting**: When appending under a Markdown heading that may appear multiple times (e.g. multiple `### Today — ...` blocks), match the **latest** heading rather than `break`ing on the first.
- **OS-native shell commands**: On Windows hosts running PowerShell, always document `node` / `python` (never Git-Bash/POSIX paths like `/c/nvm4w/nodejs/node.exe`, which silently fail in PowerShell and trigger 10+ retry loops).

---

## 3. Sync + `/new` Discipline
Editing `SOUL.md`, `AGENTS.md`, or `SKILL.md` in your git repository has **zero effect** on a running bot until:
1. The live copy under `~/.hermes/profiles/<name>/` (or Windows `%LOCALAPPDATA%\hermes\`) is updated or symlinked to the repo, **and**
2. You send `/new` in Telegram to start a fresh session (warm sessions keep the previous system prompt and history).

---

## 4. Cron Architecture: Fast `--no-agent` Briefs + Overnight Local LLM Sweeps
Separate **delivery speed** from **heavy synthesis**:

| Pattern | When to Use | Why |
| :--- | :--- | :--- |
| **`--no-agent` deterministic cron** | Morning/midday Telegram pushes (`07:30`, `08:30`) | Zero LLM tokens, `<15s` runtime, predictable formatting, capped to **3–6 actionable items** (not a 40-item wall of text) |
| **Overnight local LLM sweep** | Deep research, multi-source dossiers, draft replies | Runs on `$0` local inference while you sleep; stages structured Markdown dossiers & prepared drafts that the morning `--no-agent` brief links to |

---

## 5. Model Tiering & Thinking-Token Starvation Guard
Configure `model.default`, `agent.reasoning_effort`, and per-model `max_tokens` in `profiles/<name>/config.yaml`:
- **Local thinking models (e.g. `qwen4-35b`)**: If `reasoning_effort` is `medium` or `high` and `max_tokens` is unset (falling back to a small default), the model can burn its entire output budget inside `<think>...</think>` on continuation turns and fail with `No visible answer was produced`.
  - **Fix**: Set `agent.reasoning_effort: low` and raise `max_tokens: 16384` under `models.<model_name>` in `config.yaml`.
- **Local MoE (`qwen`)**: Best for `$0` overnight sweeps and 1-turn script-backed bots where 15–45s is acceptable.
- **Fast cloud model (`gemini-flash` / `fast` alias)**: Best for interactive mobile bots where you want `<5s` multi-turn conversational replies or multimodal voice-note grading.

---

## 6. The `> 3 Tool Calls` Regression Scorecard
After testing real messages on a bot, grade every routine turn on:
1. **Accuracy** (did the write/report match ground truth?)
2. **Tool-call count** (target: **1–2 calls** for routine tasks)

Whenever a routine request takes **`> 3` tool calls**, treat it as a bug:
- Missing CLI flag? → Add a fast-path flag (`--add`, `--status`, etc.).
- Shell path error? → Pin OS-native command syntax in `SOUL.md`.
- Stale instructions? → Sync live `SOUL.md`/`SKILL.md` and send `/new`.
