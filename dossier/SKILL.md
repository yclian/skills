---
name: dossier
description: Generic Signal -> Dossier -> Action workflow contract across work execution, research, investment theses, learning mastery (WSET L3, Nuclear, Quantum, Language), and editorial publishing. Use when creating, compiling, auditing, archiving, or upgrading a living Markdown dossier in Oxana, wiring a new domain into Workbench/Tutti/Oxana/Mastery Spar/weekly-social-dispatch, or enforcing work vs. personal confidentiality scopes, evidence_hash idempotency, 3-layer decision stacks, 3-bucket triage, and Stretch CTAs.
---

# Generic Dossier Skill (`dossier`)

Governs the **3-Layer Dossier Pattern** across all harnesses (Antigravity, Claude Code, OpenCode, Hermes Adara, Hermes Arwen) without forcing domain-specific engines (`work-dispatch`, `financial_signals.py`, `mastery_spar`, `weekly_social_dispatch.py`, `y42-decision-alpha`) into a monolithic binary:

1. **Layer 1 — Intake (Clippings, Signals & Inline Flags)**: Atomic, source-attributed inputs harvested via **recency-window scanning** (`lastActiveTime` newest-first across DMs, unnamed `GROUP_CHAT`s, and named spaces, boosting `self_sent` & `@mention` — never brittle hardcoded room-name regexes), Jira/Confluence/Loom, Simply Wall St/Seeking Alpha/Substack, textbook notes, inline `MISSING`/`CLARIFY`/`ELABORATE`/`UNSURE` flags, and `💡 SCAR:` observations.
2. **Layer 2 — Living Dossier (State & Synthesis)**: A persistent Obsidian Markdown note inside a scope-isolated **`Workbench/`** (or canonical topic bank) holding a **North Star / Executive Summary**, **Core Mechanics / Causal Matrix**, **Real-World Anchors & Field Notes**, optional **Working Draft** (prep-only), and **Action / Spar / Stretch CTA Queue**.
3. **Layer 3 — Pluggable Action Surfaces (Middle Mile & Final Mile)**: Consumers only trigger when a dossier crosses the ripeness threshold or its `evidence_hash` changes.

> **Terminology**: The *engine/verb* (`work-dispatch`, `y42-decision-alpha`, `weekly-social-dispatch`) harvests signals and dispatches briefs; the *`dossier`* (`<KEY>.md`, `Nuclear Technology & Economy Dossier.md`, etc.) is the living **output artifact** it produces.

---

## 1. Confidentiality Scope & Karpathy Epistemic Vault Layout

Organize vaults **Scope-First** (enforcing trust/ACL boundaries), then **Epistemic-Layer-Second** inside each scope:

- **`work/<company>`** (e.g., `work/servicerocket`):
  - Strictly bound by employer NDA and Imlad Decisions #8 & #14 (*Work data at rest only on Adara/Aili/GCP, never on Arwen; never routed to consumer clouds*).
  - **Sanitization Gate**: Customer names, internal tickets, and proprietary metrics never cross into `personal/*` or `editorial` dossiers. Only generalized architectural lessons or anonymized scars may be promoted.
- **`personal/<project|domain>`**:
  - Sovereign personal ventures and mastery tracks: `personal/imlad`, `personal/vaulted-wine`, `personal/y42`, `personal/wset-l3`, `personal/nuclear-energy`, `personal/quantum`, `personal/language`, `personal/www`.

### Epistemic Folder Separation (Inside Each Scope)
Never mix high-churn machine working memory with durable human logs or promoted canon:
```text
<ScopeRoot>/
├── Journal/          # Pure human logs (e.g. Y26.Wxx weekly notes ONLY)
├── Workbench/        # Ephemeral machine working memory (dossiers, pulse.md, overnight-brief.json, <WEEK>-Validation-Summary.md)
│   └── Archive/      # Auto-archived closed dossiers (<week-or-YYYY-MM>/)
├── Decisions/        # Promoted human canon (approved decisions)
└── Rules/            # Dynamic living canon playbooks (e.g. YC Decision Principles.md)
```
- **No `_` prefix & NOT in Obsidian Excluded files**: Humans still Quick-Switch (`Ctrl+O`) into `Workbench/` dossiers to read them.
- **No dot-folders**: Obsidian Sync ignores dot-prefixed paths (`.munin/`, `.state/`).
- **No transient queue JSONs in Obsidian**: Cross-perimeter job queues live in **Tutti (`:49380`, `tutti.db`)**, never inside Obsidian Sync.

---

## 2. Dossier Archetypes (`dossier_type`)

| Archetype | Typical Scopes | Stage 1: Intake Trigger | Stage 2: Living Synthesis | Stage 3: Middle Mile & Final Mile (Stretch CTA) |
| :--- | :--- | :--- | :--- | :--- |
| **`execution`** | `work/servicerocket`, `personal/imlad`, `personal/vaulted-wine` | Recency-window triage & discovery (Jira, Confluence, Loom, GChat DMs/groups/spaces, Git, Toggl). | Context brief, requester/who-asked, blockers, $\le 25\text{m}$ wins, `## 🛠️ Working Draft` (prep-only), `💡 Field Notes & Scars`. | **Middle**: 3-bucket mobile triage (`pulse.mjs --apply`).<br>**Final**: Shipped deliverable + sanitized `💡 SCAR:` promoted to Editorial. |
| **`research`** | `work/servicerocket`, `personal/*` | Architecture question, vendor/RFC comparison, or spike. | Problem framing, options comparison matrix, constraints, Inversion/risk check, and recommendation. | **Middle**: Peer/stakeholder review.<br>**Final**: Approved ADR / implementation ticket (mark `status: superseded` with `superseded_by` once handed off). |
| **`investment-thesis`** | `personal/y42` | **4-Gate Shortlist** (70/30 Anti-Study $\to$ Quant/F-Score $\to$ Portfolio Gap/Rotten Timber $\to$ Dislocation/Catalyst) + external signals. | North Star thesis, forensic financials/value-chain inelasticity, **Inversion / Kill Memo** (top 3 failure modes), rolling `Signal + So-What`. | **Middle**: Sunday Strategic Digest & Thesis Check.<br>**Final**: **"Support or Stop Me"** trade guardrail + **4-Quadrant Attribution** (*Deserved Win*, *Lucky Win*, *Bad Loss*, *Honest Loss*). |
| **`learning`** | `personal/wset-l3`, `personal/nuclear-energy`, `personal/quantum`, `personal/language` | Study notes, inline gap flags (`MISSING`, `CLARIFY`, `ELABORATE`, `UNSURE`), clippings, weak FSRS cards. | Executive Summary + **Causal / Value-Chain Matrix** + **Real-World Anchors** (`Tasting Notes.md`, `Y42` tickers). | **Middle**: Active recall & `[!spar]` FSRS drills in `Oxana` (`svc:ask`) and Telegram.<br>**Final (Stretch CTA)**: Wine Legionnaires / `vaulted-wine` curation, Y42 `investment-thesis` upgrade, or published deep dive. |
| **`editorial`** | `personal/www` | Promoted `💡 SCAR:` / `💡 SEED:` bullets from `execution`, `investment-thesis`, or `learning`. | Contrarian hook, concrete mechanism/numbers, personal scars, dynamic writing-skill rules, and `Published vs. Skipped` calibration ledger. | **Middle**: **X-First** (0-interview) draft $\to$ optional `li <POV>` LinkedIn expansion.<br>**Final**: Published post + `/shipped <x-url>` oEmbed ingestion into `dotcom/content/timeline/` & Calibration Ledger. |

---

## 3. Universal Markdown Dossier Anatomy

```markdown
---
scope: work/servicerocket | personal/imlad | personal/vaulted-wine | personal/y42 | personal/wset-l3 | personal/nuclear-energy | personal/quantum | personal/www
dossier_type: execution | research | investment-thesis | learning | editorial
status: seeding | ripening | actionable | evergreen | superseded
superseded_by: "[[Optional/Target]]"
ripeness_score: 0..5
evidence_hash: <12-char SHA-256 of normalized body + source inputs>
last_compiled: YYYY-MM-DD
host: adara | arwen | aili
model: qwen4-35b | gemini-flash-work | gemini-pro | manual
source_notes:
  - "[[Primary Source Note]]"
stretch_cta: "Concrete final-mile decision, curation, or publication unlocked by this dossier"
---

# <Dossier Title>

## 🎯 1. North Star & Executive Summary
- High-density synthesis of the domain, decision, or initiative (including Requester / Who Asked for `execution`).
- Resolves flagged `MISSING`, `CLARIFY`, `ELABORATE`, or `UNSURE` gaps from intake notes.

## 🧬 2. Core Mechanics & Causal Matrix
- **`learning` (WSET L3)**: `Factor / Winemaking Choice` -> `Vine / Chemical Mechanism` -> `Structural & Sensory Impact in Glass`.
- **`learning` (Nuclear / Quantum)**: `Value-Chain Layer / Physics` -> `Technical / Regulatory Bottleneck` -> `Economic Rent & Y42 Ticker Exposure`.
- **`execution` / `research`**: `Dimension` -> `Current Reality / Options` -> `Gap / Trade-off / Recommendation`.
- **`investment-thesis`**: `Layer / Metric` -> `Structural Moat / Bottleneck` -> `Inversion / Kill-Memo Trigger`.
- **`editorial`**: `Default Industry Assumption` -> `Real-World Failure / Scar` -> `Decision Prescription`.

## 📡 3. Clippings, Real-World Anchors & Field Notes
- **Real-World Anchors**: Lived links (`[[Tasting Notes]]`, `[[Wine Legionnaires]]`, `[[Y42 Portfolio Architecture]]`, shipped tickets/PRs).
- **Clippings & Signal Log**: Dated, source-linked takeaways.
- **💡 Field Notes & Scars**: 1-line lived observations prefixed with `💡 SCAR:` or `💡 SEED:`.

## 🛠️ Working Draft & Prepared Answers (Optional — Prep Only)
> [!IMPORTANT] Prepared for human review only. Do NOT mutate external systems automatically.

## ⚡ 4. Action, Spar & Stretch CTA Queue
- **Open Knowledge / Execution Gaps**: Unresolved `MISSING` / `CLARIFY` / `ELABORATE` items.
- **Final Mile — Stretch CTA**: Concrete real-world actions unlocked by this dossier.
- **Middle Mile — Active Recall Drills (`[!spar]`)**: Canonical FSRS callout blocks consumed by `Oxana` and `Mastery Spar`.
```

---

## 4. Operational Invariants & Fleet Architecture

### 4.1 `evidence_hash` Idempotency Gate
Before running an LLM synthesis pass on any dossier:
1. Compute a deterministic 12-char SHA-256 hex digest over the **normalized body (excluding frontmatter `evidence_hash`) + harvested intake bundle**.
2. If `evidence_hash` matches frontmatter and `--force` is not set, **skip (`0` LLM tokens)**.
3. If changed, re-compile and update `evidence_hash` + `last_compiled`.

### 4.2 Deterministic Ripeness Score (`0..5`)
- `+1`: Populated `## 🎯 1. North Star & Executive Summary` ($\ge 80$ non-placeholder chars).
- `+1`: $\ge 3$ data rows in `## 🧬 2. Core Mechanics & Causal Matrix`.
- `+1`: $\ge 2$ Real-World Anchors or dated Clippings in `## 📡 3`.
- `+1`: $\ge 1$ personal `💡 SCAR:` / `💡 SEED:` or lived tasting/trade observation.
- `+1`: Zero unresolved `MISSING`/`UNSURE` blockers (or a populated `stretch_cta` ready to execute).
- **Threshold**: `weekly-social-dispatch` only pitches from dossiers/seeds with `ripeness_score >= 3` and at least one personal scar/anchor; otherwise it holds fire instead of emitting filler.

### 4.3 The 3-Layer Decision & Taste Stack
Never rely solely on hardcoded rules (brittle) or static prompts (rot in 3 weeks):
1. **Layer 1 — Deterministic Guardrails (Code)**: Hard invariants (`evidence_hash`, NDA/DLP gates, ripeness math, FSRS scheduling, `linter.py`, archive retention).
2. **Layer 2 — Living Canon `.md` (~1.2k tokens, loaded dynamically at runtime)**:
   - *Work*: `Work/ServiceRocket/Rules/YC Decision Principles.md`
   - *Editorial*: `Oxana/Skills/shortform-writing/SKILL.md` + `Commitments/Writing/Writing style guide - the Functional Architect.md` + `Editorial Dossier & Calibration Ledger.md`
   - *Investment*: `Personal/Finance/Y42 Portfolio/Y42 Investment OS.md`
3. **Layer 3 — "Draft vs. Actual" Calibration Distiller**: Weekly `$0` local `qwen4-35b` pass comparing what dossiers *proposed* vs. what you *actually shipped* (Chat/Jira replies, `/shipped <x-url>` oEmbed, closed D2 trades, FSRS lapses) to propose 1–2 candidate principles for human `[x]` promotion.

### 4.4 Presentation & Triage Standards (Human Surfaces)
1. **LLM "Newsroom Anchor" Rollup (`## 🎙️ Overnight Desk Brief` + `overnight-brief.json`)**:
   - At the end of any batch compile pass, run one final `$0` local LLM call grounded strictly in run telemetry (`duration`, `refreshed` vs. `skipped` vs. `failed`, verdict split, tool/OAuth warnings) for a candid 2–4 sentence human-voice summary—with a deterministic 1-line stats fallback if stale (`>18h`) or errored.
2. **3-Bucket Triage Layout (Lowest Friction First, Identical Across Cron & Interactive)**:
   - **`🟢 READY TO CLOSE (0 min — 1-tap)`**: Strictly `SOLVED` / oracle-verified items with `↳ ✅ <evidence> → L<N> x`.
   - **`🟡 ALMOST DONE / 2-MIN UNBLOCK`**: `[DRAFT]` / `[PARTIAL]` items explicitly stating `Done: ... · Left: ...`.
   - **`🔴 NEEDS YOUR CALL (focus)`**: Genuine decisions/reviews (capped at 2–3).

### 4.5 Safe Auto-Archive Lifecycle (3-Rule `OR` Retention)
A dossier stays in `Workbench/` if **ANY** of these holds:
1. Matches an open `[ ]` item in the active tracker (`Y26.Wxx` / active cycle), **OR**
2. Explicitly `[[wikilinked]]` anywhere in the active tracker, **OR**
3. Modified within the **last 7 days** (protects freshly closed dossiers until the weekly Distiller runs).

Only when all 3 fail does the archive sweep move it to `Workbench/Archive/<week-or-YYYY-MM>/`.

### 4.6 Model Tiering, Runtime Cascade & Queue Transport
- **Interactive vs. Async Model Tiering** *(empirically validated)*:
  - Use **fast cloud (`gemini-flash-*`, ~8s)** for interactive mobile/Telegram triage where latency breaks 1-tap UX.
  - Use **local `$0` (`qwen4-35b`, 69–105s)** for async overnight compilation, `QueuePoller` deep prep, and weekly Distillers.
- **Runtime-Agnostic Provider Cascade (Inversion of Control)**:
  - Never hardcode a single cloud API key inside a dossier script. Detect active agent sessions (`CLAUDECODE`, `ANTIGRAVITY_AGENT`, `GEMINI_CLI` $\to$ emit structured packet for the parent session model) or cascade `Explicit Local/LiteLLM URL` $\to$ `Gemini / GCP Vertex ADC` $\to$ `Anthropic / OpenAI`, logging the selected provider.
- **Unified Queue Transport (Tutti `:49380` — Door C CLI/HTTP + Door A Mail Airlock)**:
  - Cross-perimeter handoffs (`ADARA\hermes` $\to$ `ADARA\yclian`, `qwen4`/`pr-review`/`mail-ops`/`claude`/`agy`) route through **`Tutti :49380` (`tutti.db`)** with 15m atomic leases (`/claim`, `/complete`), unified `tgo`/`tdrop` nonces, and instant **`⏳ started...`** + **completion** Telegram pings.
  - Keep **Door C (CLI/HTTP)** for bots/workers (`0` MCP schema tokens); reserve **Door A (Mail Airlock)** strictly for off-Tailnet SaaS (`Muse`, `Instinct`, `Spark`, `imlad-broker@`).
- **Safe Opt-In Advisory Write-Back** *(e.g. `--post-pr-review`)*:
  - Dossier workers are **prep-only by default**. Any opt-in external posting requires: (1) transparent banner (`🌚 Automated pre-review by YC (<model> + <skill>) — advisory only, he will follow up ASAP!`), (2) commit/content-hash idempotency marker (`<!-- ...:commit=<hash> -->`) for zero spam, (3) explicit repo/target allowlist, and (4) signal gate ($\ge 1$ concrete finding).
