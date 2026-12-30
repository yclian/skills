---
name: leverage-critique
description: Operationalizes YC's 4-step architectural critique and compounding loop when reviewing a teammate's skill, script, automation, or workflow. Use when asked to critique a workflow, review a skill/tool sprawl, check whether an existing platform already covers an ask, or turn a one-off review into compounding leverage (patch the instance, raise the upstream platform ask, capture tooling friction, and encode the critique into evals/linters).
---

# Leverage Critique Loop

How to critique a teammate's bespoke workflow, skill, or automation and turn a single review into compounding organizational leverage.

This operationalizes four principles from [yclian.com/systems](https://yclian.com/systems):
- **Diagnose deeply and reason backward** (#8) - inspect canonical reality before prescribing.
- **Minimize upkeep and guard ownership** (#5) - push shared fan-out into the platform once instead of paying per-user upkeep/tokens forever.
- **Expose friction and break failure chains** (#6) - fix the tooling papercuts you hit during the review so nobody pays that tax twice.
- **Shape the environment** (#10) - encode the critique into automated evals or advisory checks instead of relying on personal memory.

---

## When to use

- A teammate shares a new skill, prompt, script, or agent workflow that wires multiple external tools/MCPs together.
- Someone asks "does our platform already support this?" or "should we build this as a skill vs. in the core app?"
- You are reviewing an architecture or PR and want to convert the finding into durable leverage rather than a one-off comment.

---

## The 4-step operating loop

### Step 1: Audit against canonical platform reality (code, not memory)

Before critiquing, read the actual source code of the canonical platform (app, MCP server, bots, sync jobs). Never guess capabilities from old docs or memory.

Produce a two-column split:
1. **Already supported today** - exact endpoints, composite MCP tools, or existing personas that already solve parts of the ask (with file/tool references).
2. **Genuine platform gaps** - the narrow delta the platform truly cannot do yet.

Look specifically for **underused canonical tools** (e.g. connecting a platform MCP only for one narrow leaf tool like `deals_list` while fanning out across 3+ external MCPs for data the platform already joins server-side).

### Step 2: Patch the instance + frame the upstream platform ask

Never stop at "you shouldn't do it this way." Deliver two artifacts together:
1. **A concrete patch** (`.patch` / `.diff` or minimal PR) that swaps raw multi-tool fan-out for existing canonical/composite tools right now, cutting tokens, latency, and maintenance immediately.
2. **A succinct upstream request** for the platform owner naming the exact 1-3 missing capabilities (and why moving them server-side beats every user re-engineering them in bespoke prompt/skill files).

Keep the message to the author short, peer-to-peer, and actionable (no lecturing, no fluff).

### Step 3: Capture the friction you hit along the way

Whenever the investigation itself exposes operational friction (broken auth scopes, stale caches, shell quoting traps, missing runbooks), **do not walk past it**:
- Update the relevant CLI/tooling skill immediately, or create one in the right shared skills repo.
- Record only **verified** fixes and failure modes observed in the session.

### Step 4: Encode the critique into the environment

If a pattern is worth catching once, it is worth catching automatically:
- Add an **advisory** (non-blocking) check or optional eval flag to the relevant registry/CI/linter (e.g. `eval_skills.py --critique-context-mcp`) so future submissions surface the same architectural nudge without requiring you in the loop.
- Keep admission gates clean: architectural critiques advise; only safety/integrity violations block.

---

## Output checklist

Before closing a critique session, verify all four outputs exist (or were explicitly skipped with reason):

- [ ] **Reality audit:** Verified against source code (what exists vs. real gaps).
- [ ] **Immediate relief:** Concrete patch/diff for the author + crisp upstream feature ask.
- [ ] **Friction captured:** Any tooling/CLI gotcha hit during the review is now in a skill or runbook.
- [ ] **Systemized check:** The anti-pattern is encoded as an advisory eval/lint rule so the environment carries it forward.
