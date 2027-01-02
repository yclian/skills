# Resilience, State & Production Safety

Battle-tested rules from production incidents across serverless functions, background batch jobs, and enterprise integrations.

---

## 1. Mutation Safety: Explicit Dry-Run & Idempotent Upsert

### A. Explicit Dry-Run Gate
Every write-capable script, batch processor, or operational CLI must accept an explicit `dryRun` parameter/flag (`--dry-run`, `DRY_RUN=true`, or script parameter):
- **Never infer dry-run from ambient runtime metadata** (for example, checking whether a deployment status is `TESTING` when the platform only executes `SCHEDULED` deployments—which turns the live branch into dead code).
- In `dryRun` mode, execute the full read, classification, and payload-construction pipeline, then log the exact would-be mutation payload at `INFO`/`AUDIT` and skip the external write.
- Ship new scheduled jobs with `dryRun = true` by default until discovery and threshold tuning are verified against live data.

### B. Upsert Over Blind-Create, Atomic Serialization & Forward-Only History
Background jobs, webhooks, Map/Reduce stages, CI seeders, and queue consumers operate under **at-least-once and concurrent delivery**: they *will* re-run or collide on timeout, crash, or parallel execution.
- **Never blind-create** a record or side effect assuming single-threaded, once-only execution.
- Always derive or require a **stable external/idempotency key** (`externalId`, `dedupeSignature`, or deterministic hash) and perform a lookup-then-update (or atomic upsert).
- **Serialize check-then-act invariants at the state boundary**: Quotas, first-time bootstrap, and unique provisioning race under concurrent requests unless serialized by a transaction-scoped lock/unique constraint or re-verified on conflict, and proven with a concurrent boundary test (`Promise.allSettled`).
- **Evolve merged state history forward only**: Once a schema migration or append-only ledger entry merges to the shared branch, treat it as immutable; ship a new forward migration for any fix.
- Advance watermarks/cursors **only** when the stage completes with zero unhandled item errors, so failed items are retried on the next window rather than silently dropped.

---

## 2. Error Classification & Bounded Retries

### A. Classify Before Retrying
Not all failures deserve a retry:
- **Permanent (`4xx` except `429`, validation/schema errors, missing permissions)**: Do **not** retry. Log `ERROR` at the failure site with full request context and fail fast.
- **Transient (`429 Too Many Requests`, `502`/`503`/`504`, network socket resets)**: Eligible for bounded retry.

### B. Never Busy-Wait (No CPU Spin-Loops)
- **Forbidden**: `while (Date.now() < start + delayMs) {}`. Spin-waiting burns CPU quota, starves event loops, and triggers platform governance kills.
- **In standard async runtimes**: Use non-blocking timer backoff with jitter (`await new Promise(r => setTimeout(r, delayMs))`).
- **In constrained runtimes without non-blocking sleep**: Perform at most **2–3 bounded immediate retries** for transient network blips, then let the item fail and rely on **idempotent upsert + the next scheduled run** for temporal backoff.

### C. No Failure Masking (Preserve Primary & Teardown Errors)
- **Never merge expected non-errors with real outages in one fallback**: A pipeline fallback (`cmd | filter || true`) or blanket `catch` that treats empty matches, concurrent already-exists, or framework control-flow signals the same as 5xx/network outages silently turns broken infra into green false-positives (or breaks happy-path control flow). Isolate upstream fetch/execution from downstream filtering, and classify caught values explicitly.
- **Preserve both primary and teardown failures**: When both a primary operation/test and its cleanup/restore step fail, log the cleanup error at `ERROR` before rethrowing the primary error (or throw `AggregateError`) so shared fixtures and state are never left dirty silently. Always exit non-zero on unresolved script/CI errors.

---

## 3. Multi-Instance State Persistence

Serverless platforms (Cloud Run, Cloud Functions, Lambda, Vercel) scale horizontally and replace instances at any time without session affinity.

- **Never store user-mutable settings or cross-request state solely in process memory** (`this.config = ...` or module-level `let`). Instance A will accept a POST update while Instance B continues serving stale memory to the user's next GET.
- **Required Pattern**:
  1. Persist all mutable state to an external backing store (Firestore, Postgres, KV, Secret Manager).
  2. Hydrate on cold start.
  3. **Read-through on admin/settings views** so operators always see committed truth.
  4. If in-memory caching is used on a hot path (e.g., KMS decrypted token cache), bound it with an explicit TTL/staleness window and document that window in the spec.

---

## 4. Secret Hygiene & Fingerprint Diagnostics

### A. Secret Shell vs. Secret Value Separation
- **In IaC (Terraform)**: Declare the **secret shell/container** (`google_secret_manager_secret`) and IAM bindings (`secretAccessor`), never the secret value (`google_secret_manager_secret_version` with sensitive variables).
- **Why**: Passing secret values through Terraform variables writes plaintext secrets into `terraform.tfstate`. Populate secret versions out-of-band via CLI (`gcloud secrets versions add ... --data-file=-`) or the console.

### B. Safe Fingerprint Logging for 401 Diagnosis
When debugging silent `401 Unauthorized` or webhook signature mismatches across services, **never log the raw secret**, and never log a bare `"401 unauthorized"` that leaves operators guessing whether the caller sent an unresolved placeholder, an empty string, or the wrong key.
- Log the **received length and a short SHA-256 prefix fingerprint** alongside the expected fingerprint:

```js
import { createHash } from "node:crypto";

function secretFingerprint(val = "") {
  const fp = val ? createHash("sha256").update(val).digest("hex").slice(0, 8) : "none";
  return { len: val.length, fp };
}
// Example log on 401:
// auth_failed: recv={len:32, fp:"a1b2c3d4"} exp={len:44, fp:"9f8e7d6c"}
```
- `recv.len === 32` (matching `{custsecret_...}` literal length) immediately diagnoses a platform secret-restriction failure without exposing any credential.

---

## 5. Logging Discipline & PII Redaction

1. **Log `ERROR` at the Failure Site**:
   - Always log `ERROR` inside the `catch` block where the failure occurs, including the entity key, endpoint, and stack/status.
   - End-of-job summaries are recaps (`WARN` or `INFO`); never swallow site errors into an `INFO`-only summary that looks green in log monitors.
2. **Redact a Shallow Copy, Never Live Data**:
   - When stripping PII or tokens before logging, clone the object first (`const safe = { ...payload, token: "[REDACTED]" }`). Mutating the live object in place corrupts downstream business logic.

---

## 6. Scheduled Jobs on Hermes (`hermes cron`, observed 2026.W48)

- **Schedules run in the machine's local time**: `hermes cron create` has no `--timezone`. Write the schedule in the host's local zone, and pass every option before the schedule argument.
- **Jobs run as the `hermes` Windows user**: the gateway executes jobs as `hermes`, not the operator. A job that needs the operator's checkout, SSH key or cookie fails unless it runs as the operator or `hermes` has its own copy.
- **`hermes cron run <id>` does not prove the scheduled run**: from a CLI it runs in the caller's context (user, environment, credentials). Prove a job by the gateway's own scheduled run: fresh output and exit code 0.

---

## 7. Batch Pipelines, Content-Addressed Caching & Unattended Syncs (Observed 2026.W50)

1. **Content-Addressed Caching Over Boolean "Done" Flags (`evidence_hash`)**:
   - Never skip expensive or LLM batch work with a static boolean marker (`<!-- ENRICHED -->`, `processed=true`) when upstream evidence can mutate after the first run.
   - Always harvest cheap deterministic inputs first, compute a stable `sha256` `evidence_hash` (stamped in output frontmatter/metadata), and skip **only** when `prev_hash === current_hash`. New Jira comments, Chat replies, or memory sessions automatically trigger re-evaluation with zero blind staleness.
2. **Deterministic Rebuild Over Incremental Append for Derived Views**:
   - Appending rows to a summary or index file (`Validation-Summary.md`) inevitably drifts when source items close (`[x]`) or change status.
   - Rebuild derived indexes deterministically from current live source state on every run.
3. **First-Class Authenticated CLIs Over Bespoke Scrapers / Heavy MCPs in Batch Jobs**:
   - Headless batch jobs break on fragile custom OAuth scrapers and bloated MCP tool schemas. Prefer first-class authenticated CLIs (`gws`, `twg`) invoked via `execFileSync` (passing raw JSON strings as args to bypass PowerShell 5.1 quote-stripping) under the operator's OS credential boundary.
   - Keep low-privilege interactive bots separated from operator OAuth credentials by a narrow file queue (`Queue/*.json` drained by a scheduled operator task) rather than elevating the bot.
4. **Never Share Third-Party Default OAuth Client IDs in Production Backups**:
   - Shared global `client_id`s (e.g., rclone's default Google Drive client) inherit noisy-neighbor `403 RATE_LIMIT_EXCEEDED` failures on large syncs and sudden deprecation cutoffs. Always provision a dedicated personal/org OAuth client for unattended recurring cloud syncs.
