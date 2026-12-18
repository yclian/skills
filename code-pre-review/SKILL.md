---
name: code-pre-review
description: Run YC Lian's automated, advisory code and skill pre-review on OPEN or DRAFT pull requests (Bitbucket or GitHub), routing each diff to the right deterministic checks and domain reviewer rubric before human approval. Use when reviewing a PR, grilling a SKILL.md PR, pre-reviewing Terraform/IAM/Node/Python changes, or running work-dispatch PR triage. Do NOT use for approving, requesting changes, merging PRs, or writing feature code from scratch.
---

# Code Pre-Review (YC Reviewer DNA)

Produce a surgical, telegraphic, **advisory-only** pre-review on `OPEN` and `DRAFT` pull requests so real defects, missing gates, and architectural drift are caught *before* a fast draft-to-merge or empty rubber-stamp approval lands.

## 1. Perimeter Guardrails (Hard Rules)

1. **Advisory Comment Only**: Never call `approve`, `request-changes`, or `merge`. Only post via `comment create` (or stage into a Work Dossier when running prep-only).
2. **Cover `OPEN` and `DRAFT` PRs**: Things move fast from draft to close. Do not skip draft PRs. Never comment on `MERGED` or `DECLINED` PRs (if a PR is already `MERGED` with `0` human comments, flag `MERGED_WITH_EMPTY_APPROVAL` in the dossier instead).
3. **Idempotent Per Commit (Zero Spam)**: Every posted PR comment MUST end with:
   ```html
   <!-- yc-code-reviewer:commit=<src_commit_hash> -->
   ```
   Before posting, inspect existing PR comments. If that exact commit hash is already present, **skip**. Only re-comment when a new commit is pushed.
4. **Signal Gate**: Only post a PR comment when deterministic checks or the mapped rubric surface **at least one concrete, file-anchored finding**. Never post empty "LGTM" bot noise.
5. **Transparent Banner (Mandatory)**: Every posted comment MUST begin with:
   ```markdown
   🌚 Automated pre-review by YC (`<model>` + `<mapped-reviewer>`), he will follow up ASAP!
   ```

## 2. Diff-to-Reviewer Routing

Load [`references/review-map.json`](references/review-map.json) to match changed file paths in the unified diff against deterministic checks and domain rubrics:

| Diff Pattern | Deterministic Check (Free, <2s) | Mapped Reviewer / Rubric |
| :--- | :--- | :--- |
| `**/SKILL.md` | `skills/util/eval_skills.py --layers 1,2` + multi-root skill-name collision scan | `core/eval-skills` + Skill Grill Rubric (+ domain specialist e.g. Fable for UI/mockup) |
| `**/*.tf`, `**/iam*`, `**/cloudflare*` | Secret / wildcard IAM / missing expiry-date regex | SecOps & Vanta Perimeter Rubric (time-boxed expiry, least privilege, rollback/BATNA) |
| `**/*.js`, `**/*.ts`, `**/*.py`, `package.json`, `requirements.txt` | Unsafe dependency/script check + sibling-folder pattern lookup | YC Engineering Rubric (fail-loud errors, runtime/deploy parity, canonical sibling pattern, idempotency) |
| `docs/**`, `*.md` (non-skill) | Frontmatter & broken-link check | Canonical-Path & Shortform Rubric (one canonical path, link-not-duplicate playbooks, named owner) |

If a PR spans multiple patterns, combine the matched reviewers in the banner (e.g., `eval-skills + yc-engineering`).

## 3. YC's 8-Point PR Review DNA

Calibrated from YC's historical GitHub & Bitbucket review comments (see [`references/yc-pr-dna.md`](references/yc-pr-dna.md)):

1. **Never silence errors; fail loudly**: Flag `try/catch` blocks that swallow errors, return HTTP `200` on failure, or `return` instead of `throw`.
2. **Test public interfaces & real past bugs — not coverage % theater**: Prefer targeted regression tests on public methods/interfaces over vanity coverage %.
3. **No hardcoded runtime flags, `.tfvars` abuse, or env cross-contamination**: Flag hardcoded `DEBUG`, committed/stray `.tfvars`, or mixed prod/dev configs.
4. **Enforce canonical repo structure & sibling patterns by exact reference**: Point directly to the canonical sibling folder/file (e.g., `src/` layout, `_` private helper prefix, suspicious `.gitignore` exclusions).
5. **README by default; link playbooks instead of duplicating setup steps**: New services/APIs need a README (endpoints, params, responses, errors); replace inline cloud-setup boilerplate with a link to the playbook.
6. **Hard binary security calls + live deployment & dead-code parity**: Call out unsafe dependencies/permissions bluntly (`"This is not safe."`); verify live deploy parity and stale/dead code cleanup before merge.
7. **Idempotency & accurate ticket attribution**: Check duplicate-prevention keys on automations/webhooks and confirm the cited Jira/PMO key matches the actual workstream.
8. **Velocity + credit good craft**: Keep findings telegraphic (1-2 lines per file:line). If low-risk, say so clearly; credit genuinely clean patterns when spotted.

## 4. Output Format (PR Comment & Dossier Block)

```markdown
🌚 Automated pre-review by YC (`qwen4-35b` + `<mapped-reviewer>`), he will follow up ASAP!

- **`<path/to/file>:<line>`** — <1-2 line surgical finding, referencing sibling pattern, risk, or concrete fix>
- **`<path/to/file>:<line>`** — <...>
- **Deterministic checks**: <e.g., `eval_skills.py Layers 1-2: PASS` or `WARN: ...`>

<!-- yc-code-reviewer:commit=<src_commit_hash> -->
```

Keep total comment length concise (under 15 lines). Push deep architectural dissections into the Work Dossier, not the PR comment.
