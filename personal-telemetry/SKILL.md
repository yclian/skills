---
name: personal-telemetry
description: Agnostic personal & engineering observability framework that measures Work, Projects, Systems (dotfiles/skills/infra), and optional Wellness without vanity metrics or vendor lock-in. Includes a zero-dependency Git/determinism CLI + Markdown reporter, with optional Toggl time tracking, Google Health API v4 biometrics, and Postgres/Grafana dashboards.
allowed-tools:
  - run_command
  - read_file
  - write_file
  - edit_file
example-prompts:
  - "Set up personal-telemetry for my git repos and generate a 30-day Markdown report."
  - "Help me configure telemetry.yaml to separate my work repos, side projects, and AI skills/dotfiles."
  - "How do I measure whether my AI skills and workflows are actually increasing deterministic code output?"
  - "Add optional Toggl time tracking or Google Health API sleep telemetry to my personal observability setup."
---

# Personal Telemetry (`personal-telemetry`)

A modular, privacy-first observability skill for solo builders and AI-augmented engineers who want to correlate **focus, AI capability investment, actual shipped output, and optional wellness** — without corporate vanity metrics, manual logging, or mandatory heavy infrastructure.

---

## 1. Core Principles

1. **Customize the Domains, Keep the Spine:** Everyone splits life differently. Configure your own domains in `telemetry.yaml` — the default 3+1 template is:
   - **`Work`** — Day-job repos, deliverables, and time logs
   - **`Projects`** — Side projects, open-source builds, outward-facing products
   - **`Systems`** — Personal workflows, dotfiles, agent skills, homelab/automation infra
   - **`Wellness`** *(optional substrate)* — Sleep, resting heart rate, HRV
2. **Classify Git Diffs by File Type (Celebrate Determinism):** Rather than guessing "human vs. AI-generated" lines, classify diffs deterministically into 4 toggleable buckets (excluding lockfiles, `dist/`, `node_modules/`, and vendored code):
   - **`code`** — Executable logic (`.py`, `.ts`, `.rs`, `.go`, `.sql`, `.sh`, `.ps1`, infra YAML)
   - **`tests`** — Unit/integration tests & evals (keeps AI-generated code honest)
   - **`docs`** — Specs, ADRs, markdown docs (first-class output, distinct from skill churn)
   - **`skills`** — Agent skills (`SKILL.md`, `AGENTS.md`, `CLAUDE.md`, prompts) — tracks *capability investment* so you can compare skill growth against downstream `code` + `docs` output
   - **Code Determinism % (`Systems`):** `(code + tests) ÷ total_lines` — celebrates graduating fragile prompts/manual habits into deterministic code.
3. **Metadata-Only by Default:** Store project keys, repo names, counts, durations, and line deltas — never customer names, ticket titles, or raw prose.
4. **Progressive Stack (Grafana & Toggl Are Optional):**
   - **Tier 1 (Zero Infra — 60 seconds):** Local SQLite + Markdown CLI report (`scripts/telemetry.py report`).
   - **Tier 2 (Optional Connectors):** Add Toggl Track v9 (time), Google Health API v4 (sleep/HRV), or markdown journal closures.
   - **Tier 3 (Optional Visuals):** Pipe JSONL (`--format jsonl`) into Postgres + Grafana for live heatmaps, trends, and top-bar toggles.

---

## 2. Guided Setup Workflow (For Agents & Humans)

When helping a user adopt this skill, **do not assume their repo layout, time tracker, or dashboard tool**. Walk through these 4 steps:

1. **Discover & Configure (`telemetry.yaml`):**
   - Copy `telemetry.example.yaml` to a private config path (e.g. `~/.config/personal-telemetry/telemetry.yaml`).
   - Ask the user for:
     - Their git author email(s) (`git config --global user.email` + any work email)
     - Their local repo roots or explicit repo mappings into `Work`, `Projects`, and `Systems`
     - Which optional modules they want: **CLI Markdown only** vs. **Grafana/Postgres**, **Toggl**, **Wellness (Google Health / Fitbit)**
2. **Initialize & Backfill Git (Zero External Dependencies):**
   ```bash
   python scripts/telemetry.py init --config ~/.config/personal-telemetry/telemetry.yaml
   python scripts/telemetry.py scan-git --config ~/.config/personal-telemetry/telemetry.yaml --days 90
   ```
3. **Generate Immediate Insight (No Grafana Required):**
   ```bash
   python scripts/telemetry.py report --config ~/.config/personal-telemetry/telemetry.yaml --days 30
   ```
   Outputs a clean Markdown report covering:
   - Domain focus split (`Work` / `Projects` / `Systems`)
   - Weekly `+added / -deleted` breakdown by `code`, `tests`, `docs`, `skills`
   - Commits & PR merges per repo
   - `Systems` **Code Determinism %**
   - Human active-hours summary (from commit timestamps, plus Toggl spans if enabled)
4. **Wire Optional Connectors & Visuals (Only If Requested):**
   - See [references/optional-backends.md](references/optional-backends.md) for:
     - **Toggl Track v9** (optional time-tracking source of truth — avoids duplicating downstream timesheet tools)
     - **Google Health API v4** (optional Fitbit/wearable sleep + RHR + HRV sync, including known OAuth & payload gotchas)
     - **Postgres + Grafana** (optional JSONL ingest schema & dashboard panel patterns)

---

## 3. Common Pitfalls to Avoid

- **Third-party study clones inflating Git stats:** Always filter commits strictly by `author_emails` *and* map only explicit repo paths/org prefixes so cloned upstream repos never pollute your metrics.
- **Background cron / always-on machine noise in Active Hours:** Never use host uptime/reachability or background batch jobs to measure human active hours — stick to human-initiated events (commit timestamps, optional manual time-tracker spans).
- **Mixing doc output with skill churn:** Keep `docs` and `skills` as separate buckets so architecture/spec writing is recognized as real output while agent-prompt edits can be toggled off when inspecting code velocity.
- **Grafana `h` unit formatting:** If using Grafana for weekly/monthly totals `>24h`, use a custom unit suffix (` h`) instead of built-in `h`, which auto-converts `40h` into `1.7 days`.
