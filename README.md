# AI Agent Skills

A collection of agent skills I find others could benefit from.

## Available Skills

### Agents & LLMOps

#### 🧩 [antigravity-extras](./antigravity-extras)
Operational tribal knowledge, hidden internals, quirks, and runbooks for **Google Antigravity / Antigravity 2.0** that agents don't natively know about themselves. Includes persistent Scheduled Tasks (sidecars), browser CDP debugging, runtime lifecycles, profile architectures, and conversation/profile syncing & merging (`sync_conversations.py`).

#### 🤖 [hermes-bot](./hermes-bot)
Operational playbook and read-only auditor for building, hardening, optimizing, and troubleshooting **Nous Research Hermes Agent** bots. Covers multi-profile single-gateway multiplexing (`hermes gateway migrate --multiplex`), Telegram bot lockdown and zero-chat token rotation, skill and `/` command menu pruning, Turn-1 `SOUL.md` fast-path shortcuts to eliminate multi-turn local-LLM exploration loops, deterministic `--no-agent` vs. overnight batch cron design, and 30-second `gateway.log` / `state.db` latency triage.

#### ⚡ [laya-system-one](./laya-system-one)
Sets up, operates, and builds with **Laya**: a local, non-autoregressive "System 1" decision engine powered by ModernBERT-large (395M). Delivers typed judgments (Choice, Noul, Score) in ~35ms on standard CPU (~842 MB RAM, $0.00 token cost). Includes 1-command installer, FastAPI daemon, Model Context Protocol (MCP) gateway for Claude Code and Antigravity CLI, and LiteLLM OpenAI proxy endpoints.

#### 🧠 [local-llm-ops](./local-llm-ops)
Hardware-grounded methodology and executable toolkit for tuning, upgrading, and benchmarking local OpenAI-compatible LLM inference stacks (`llama.cpp` + `llama-swap` on 8 GB–24 GB consumer GPUs) and System 1 decision engines (`/v1/systemone`, Laya). Includes 4 automated benchmark suites: `--n-cpu-moe` VRAM/throughput sweeping (`sweep_ncmoe.py`), a 6-task / 47-assertion CS + Parallel MCP Tool-Calling + Anti-Bash-Bypass oracle (`bench_cs_agent.py`), a repo-agnostic 4-axis real-codebase bake-off (`bench_repo_4axis.py` covering Coding, Deep-Context Testing, Red-Team Breaking, and Executive Dossiers), and a 15-case System 1 decision suite (`bench_system_one.py`).

#### 🖥️ [rex-extras](./rex-extras)
Operational knowledge agents don't natively have about Superlogical's **Rex** terminal multiplexer: install shapes and upgrade rules (Windows GUI client, WinGet server MSI and the `PATH`-shadowing trap, Linux `systemd --user` socket with linger), `init.lua` / Lua API gotchas, Windows terminal pitfalls (Redirection Guard under `sshd`, UTF-8 BOM poisoning, zero-fork OSC 7), rendering Markdown and Mermaid inside Rex panes (`glowm` presented as Ghostty, `merman-cli` ASCII), and exact per-pane auto-resume for **Antigravity CLI (`agy`)** via Rex's `OSC 7577` Program Resume Protocol.

#### 🔁 [rex-agy-resume](./rex-agy-resume) — *deprecated*
Folded into [`rex-extras`](./rex-extras) (see `rex-extras/references/agy-resume.md`). Kept for existing installs until 2027.W05.

### Engineering & DevOps

#### 📐 [engineering](./engineering) (`yclian-engineering`)
Software engineering, verification, packaging, resilience, and git history standards designed for the **agentic coding era**—where code generation is cheap, mocked unit tests become tautologies, and reality-anchored verification + clean human review are the bottlenecks. Features **Dual-Boundary (Reality-and-Oracle) Verification** (ingress reality capture via `fixtures/` and contrastive pairs, pure-transform core with TDD/property tests, egress scenario suites backed by ranked oracles and `afterEach` invariant sweeps), thin zero-magic abstractions, the 3-tier packaging progression, multi-instance state persistence, and Conventional Commit + logical-category commit squashing rules.

#### 🛡️ [fleet-restic-backup](./fleet-restic-backup)
Orchestrates multi-node encrypted backups across mixed-OS fleets (Linux servers, Windows workstations, macOS laptops) into a unified, deduplicated **Restic** repository. Implements zero-downtime SQLite `.backup` pre-hooks, Windows live Volume Shadow Copy (VSS), cross-platform SFTP link tolerance, non-fatal warning degradation, and automated Grandfather-Father-Son (GFS) retention.

#### 🔑 [gcloud-remote-auth](./gcloud-remote-auth)
Non-interactive 2-step `gcloud` CLI and Application Default Credentials (`ADC`) re-authentication workflow for AI coding agents running on remote hosts, SSH sessions, or shells without interactive `stdin`. Prevents agents from bailing out on `--no-launch-browser` prompts by spawning a detached PKCE worker (`0700` state dir), dropping a clickable OAuth link directly in chat, and completing token exchange via `finish --stdin`.

#### 🧭 [leverage-critique](./leverage-critique)
Operationalizes a 4-step architectural critique and compounding loop when reviewing a teammate's skill, script, or workflow: audit against canonical platform reality, ship an immediate patch + upstream platform ask, capture any tooling friction hit along the way into a skill, and encode the critique as an advisory eval/check so the environment carries it forward.

#### 📊 [personal-telemetry](./personal-telemetry)
Agnostic, privacy-first personal & engineering observability framework that measures customizable domains (`Work`, `Projects`, `Systems`, plus optional `Wellness`) without vanity metrics or mandatory infrastructure. Includes a zero-dependency Python CLI (`init`, `scan-git`, `report`) classifying Git diffs into `code` / `tests` / `docs` / `skills` with a `Systems` Code Determinism % metric and Markdown reporting, plus optional setup references for Toggl Track v9, Google Health API v4, and Postgres/Grafana.

### Productivity & Knowledge

#### 🍸 [calendar-tbd-recommender](./calendar-tbd-recommender)
Audits Google Calendar for events marked with placeholder locations (TBD, TBC, ???, or blank), dynamically detects travel & flight context, and recommends personalized dining, cocktail, or coffee venues from a curated taste graph. Includes direct event patching.

#### 📋 [dossier](./dossier)
Generic **Signal → Dossier → Action** workflow contract for compiling, auditing, and evolving living Markdown dossiers across work execution, technical research, investment theses, learning mastery, and editorial publishing. Enforces confidentiality scopes, `evidence_hash` idempotency, 3-layer decision stacks, 3-bucket triage, and concrete Stretch CTAs.

#### ✈️ [flight-wrap](./flight-wrap)
Turns a year of flights from Google Calendar, email (personal/work), or a manual list into a Flighty-style **Flight Passport** and **2-slide 9:16 Instagram Story Flight Wrap** — no iPhone or paid app required. Ships with a zero-dependency Python + headless Chrome renderer, true spherical great-circle arcs over a dotted world map, inline circular SVG flags, `km`/`mi` toggle, **3 themes** (`navan` purple, `batik` blue, `star` silver), and privacy-safe stat slots (`cadence`, `crossings`, `ulh`, or opt-in `business_split`).

#### ✉️ [gmail-filter-manager](./gmail-filter-manager)
Compiles, validates, and safely deploys Gmail gateway routing filters (Terraform) without hitting silent delivery-time failures. Enforces flat boolean clauses, partition symmetry, and pre-apply canary checks.

#### ✅ [todo-in-obsidian](./todo-in-obsidian)
Reviews, triages, and carries forward TODOs across weekly journal notes in Obsidian. Runs a structured backlog review with disposition codes (DAL, DSE, KIV, NIN...), effort estimates, delegability assessments, and per-item user confirmation, then closes out old notes and rolls deserving items into the new week.

#### 🎯 [work-signal](./work-signal)
Morning triage engine for a work Gmail inbox: surfaces what actually needs human attention (leadership threads, security alerts, access approvals, colleague asks), suppresses high-volume CI and vendor noise, and renders an executive Markdown brief in chat. Includes dual execution paths (Claude Gmail connector vs. local Node 18+ CLI).

## Installation

To install skills from this repository:
```bash
npx skills add https://github.com/yclian/skills.git
```
