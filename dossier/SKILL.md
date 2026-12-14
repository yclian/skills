---
name: dossier
description: Generic Signal -> Dossier -> Action workflow contract across work execution, research, investment theses, learning mastery (WSET L3, Nuclear, Quantum, Language), and editorial publishing. Use when creating, compiling, auditing, or upgrading a living Markdown dossier in Oxana, wiring a new domain into Oxana/Mastery Spar or weekly-social-dispatch, or enforcing work vs. personal confidentiality scopes, evidence_hash idempotency, ripeness scoring, and Stretch CTAs.
---

# Generic Dossier Skill (`dossier`)

Governs the **3-Layer Dossier Pattern** across all harnesses (Antigravity, Claude Code, Hermes Adara, Hermes Arwen) without forcing domain-specific engines (`work-dispatch`, `financial_signals.py`, `mastery_spar`, `weekly_social_dispatch.py`) into a monolithic binary:

1. **Layer 1 — Intake (Clippings, Signals & Inline Flags)**: Atomic, source-attributed inputs (Jira/Confluence/Loom/GChat, Simply Wall St/Seeking Alpha/Substack, textbook notes, inline `MISSING`/`CLARIFY`/`ELABORATE`/`UNSURE` flags, `💡 SCAR:` observations).
2. **Layer 2 — Living Dossier (State & Synthesis)**: A persistent Obsidian Markdown note holding a **North Star / Executive Summary**, a **Core Mechanics / Causal Matrix**, **Real-World Anchors & Field Notes**, an optional **Working Draft**, and an **Action / Spar / Stretch CTA Queue**.
3. **Layer 3 — Pluggable Action Surfaces (Middle Mile & Final Mile)**: Consumers only trigger when a dossier crosses the ripeness threshold or its `evidence_hash` changes.

---

## 1. Confidentiality & Ownership Scope (`scope`)

Every dossier declares its `scope` before its workflow archetype:

- **`work/<company>`** (e.g., `work/servicerocket`):
  - Strictly bound by employer NDA and Imlad Decision #14 (*Work data at rest only on Adara/Aili/GCP, never on Arwen; never routed to consumer clouds*).
  - Stored under `Oxana/Work/<Company>/`.
  - **Sanitization Gate**: Customer names, internal tickets, and proprietary metrics never cross into `personal/*` or `editorial` dossiers. Only generalized architectural lessons or anonymized scars may be promoted.
- **`personal/<project|domain>`**:
  - Sovereign personal ventures and mastery tracks: `personal/imlad`, `personal/vaulted-wine`, `personal/y42`, `personal/wset-l3`, `personal/nuclear-energy`, `personal/quantum`, `personal/language`, `personal/www`.

---

## 2. Dossier Archetypes (`dossier_type`)

| Archetype | Typical Scopes | Stage 1: Intake Trigger | Stage 2: Living Synthesis | Stage 3: Middle Mile & Final Mile (Stretch CTA) |
| :--- | :--- | :--- | :--- | :--- |
| **`execution`** | `work/servicerocket`, `personal/imlad`, `personal/vaulted-wine` | Preliminary triage & discovery (Jira, Confluence, Loom, GChat, Git, Toggl). | Context brief, requester/who-asked, blockers, $\le 25\text{m}$ wins, `## 🛠️ Working Draft` (prep-only), `💡 Field Notes & Scars`. | **Middle**: Checkbox execution (`pulse.mjs --apply`).<br>**Final**: Shipped deliverable + sanitized `💡 SCAR:` promoted to Editorial. |
| **`research`** | `work/servicerocket`, `personal/*` | Architecture question, vendor/RFC comparison, or spike. | Problem framing, options comparison matrix, constraints, and decision recommendation. | **Middle**: Peer/stakeholder review.<br>**Final**: Approved ADR / implementation ticket (mark `status: superseded` with `superseded_by` once handed off). |
| **`investment-thesis`** | `personal/y42` | Thesis + external signals (Simply Wall St, Seeking Alpha, Substack, D2 `Transactions`). | North Star thesis, Kill-Memo triggers, rolling `Signal + So-What` synthesis. | **Middle**: Sunday Strategic Digest & Thesis Check.<br>**Final**: **"Support or Stop Me"** trade guardrail & capital allocation. |
| **`learning`** | `personal/wset-l3`, `personal/nuclear-energy`, `personal/quantum`, `personal/language` | Study notes, inline gap flags (`MISSING`, `CLARIFY`, `ELABORATE`, `UNSURE`), clippings, weak FSRS cards. | Executive Summary + **Causal / Value-Chain Matrix** + **Real-World Anchors** (`Tasting Notes.md`, `Y42` tickers). | **Middle**: Active recall & `[!spar]` FSRS drills in `Oxana` (`svc:ask`) and Telegram.<br>**Final (Stretch CTA)**: Wine Legionnaires / `vaulted-wine` curation, Y42 `investment-thesis` upgrade, or published deep dive. |
| **`editorial`** | `personal/www` | Promoted `💡 SCAR:` / `💡 SEED:` bullets from `execution`, `investment-thesis`, or `learning`. | Contrarian hook, concrete mechanism/numbers, personal scars, and `Published vs. Skipped` calibration ledger. | **Middle**: 60-second Telegram interview.<br>**Final**: High-hit-rate LinkedIn post / X thread / Substack essay. |

---

## 3. Universal Markdown Dossier Anatomy

```markdown
---
scope: work/servicerocket | personal/imlad | personal/vaulted-wine | personal/y42 | personal/wset-l3 | personal/nuclear-energy | personal/quantum | personal/www
dossier_type: execution | research | investment-thesis | learning | editorial
status: seeding | ripening | actionable | evergreen | superseded
superseded_by: "[[Optional/Target]]"
ripeness_score: 0..5
evidence_hash: <12-char SHA-256 of harvested inputs>
last_compiled: YYYY-MM-DD
host: adara | arwen | aili
model: qwen4-35b | gemini-pro | manual
source_notes:
  - "[[Primary Source Note]]"
stretch_cta: "Concrete final-mile decision, curation, or publication unlocked by this dossier"
---

# <Dossier Title>

## 🎯 1. North Star & Executive Summary
- High-density synthesis of the domain, decision, or initiative.
- Resolves flagged `MISSING`, `CLARIFY`, `ELABORATE`, or `UNSURE` gaps from intake notes.

## 🧬 2. Core Mechanics & Causal Matrix
- **`learning` (WSET L3)**: `Factor / Winemaking Choice` -> `Vine / Chemical Mechanism` -> `Structural & Sensory Impact in Glass`.
- **`learning` (Nuclear / Quantum)**: `Value-Chain Layer / Physics` -> `Technical / Regulatory Bottleneck` -> `Economic Rent & Y42 Ticker Exposure`.
- **`execution` / `research`**: `Dimension` -> `Current Reality / Options` -> `Gap / Trade-off / Recommendation`.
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

## 4. Operational Invariants

### 4.1 `evidence_hash` Idempotency Gate
Before running an LLM synthesis pass on any dossier:
1. Compute a deterministic 12-char SHA-256 hex digest over the normalized intake bundle (source note contents, clippings, external API payloads).
2. If `evidence_hash` matches the dossier's frontmatter and `--force` is not set, **skip (`0` LLM tokens)**.
3. If changed, re-compile (preferring `$0` local `qwen4-35b` on Adara or LiteLLM on Arwen) and update `evidence_hash` + `last_compiled`.

### 4.2 Deterministic Ripeness Score (`0..5`)
Compute `ripeness_score` from the Markdown body:
- `+1`: Populated `## 🎯 1. North Star & Executive Summary` ($\ge 80$ non-placeholder chars).
- `+1`: $\ge 3$ data rows in `## 🧬 2. Core Mechanics & Causal Matrix`.
- `+1`: $\ge 2$ Real-World Anchors or dated Clippings in `## 📡 3`.
- `+1`: $\ge 1$ personal `💡 SCAR:` / `💡 SEED:` or lived tasting/trade observation.
- `+1`: Zero unresolved `MISSING`/`UNSURE` blockers (or a populated `stretch_cta` ready to execute).

**Threshold**: `weekly-social-dispatch` only pitches from dossiers or seeds with `ripeness_score >= 3` and at least one personal scar/anchor; otherwise it holds fire instead of emitting generic filler.

### 4.3 Cross-Dossier Promotion & Distiller Loop
- **Capture in Flow**: Use `pulse.mjs --scar "<observation>" [--key <KEY>]` (or write `💡 SCAR:` / `💡 SEED:` in any dossier) to log lived friction at the moment it happens.
- **Periodic Distiller**: Modeled on `work-dispatch`'s weekly `decision-distiller.mjs` -> `YC Decision Principles.md`, distill lived outcomes back into durable rules:
  - *Work*: Closed decisions -> `Work/ServiceRocket/Rules/YC Decision Principles.md`.
  - *Editorial*: `Published` vs. `Skipped` posts -> `Commitments/Building/2026-09 WWW/Editorial Dossier & Calibration Ledger.md`.
  - *Learning*: Weak FSRS cards + tasting notes -> prioritized `[!spar]` drills in `Oxana`.

### 4.4 Privilege-Split & Sync Safety
- Never store dossiers inside dot-prefixed folders (`.munin/`, `.state/`); Obsidian Sync ignores dot-paths.
- Keep `ADARA\hermes` on narrow folder ACLs (`Work\ServiceRocket\`, `Commitments\Building\2026-09 WWW\Social`); heavy OAuth/GPU compilers run under `ADARA\yclian` via `Queue/*.json`.
