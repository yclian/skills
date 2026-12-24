#!/usr/bin/env python3
"""
Repo-Agnostic 4-Axis Real-Codebase LLM Bake-Off (local-llm-ops v1.2.0)

Benchmarks any OpenAI-compatible /v1/chat/completions endpoint across 4 axes
using YOUR own local codebase (auto-discovered via --repo-dir or explicit files)
plus a strict Executive Synthesis / Dossier task:

  1. Coding (worker)           : Add an idempotent batch/dedup helper + unit tests matching repo conventions
  2. Testing / Deep-Ctx (rev)  : Recall real symbols at start/middle/end of a multi-file bundle + write 2 tests
  3. Breaking - Security (brk) : Catch planted OAuth/redirect/timing/leak vulns + latent risks with PoCs & fixes
  4. Breaking - Integrity (brk): Audit primary source file for race conditions, partial writes, auth/DoS bugs
  5. Executive Dossier (synth) : Strict rule/typography/table/cost-math compliance under a 2-4 line DM constraint

Usage:
  python bench_repo_4axis.py \
    --url http://127.0.0.1:9931/v1/chat/completions \
    --models qwen4-35b cascade-3-30b \
    --repo-dir /path/to/your/repo
"""
import argparse
import json
import pathlib
import re
import time
import urllib.request

IGNORE_DIRS = {
    ".git", "node_modules", "dist", "build", ".next", "__pycache__",
    ".venv", "venv", "coverage", "vendor", ".worktrees", "target",
}
CODE_EXTS = {".ts", ".tsx", ".js", ".mjs", ".py", ".go"}


def read_text(path: pathlib.Path, max_chars: int = 0) -> str:
    txt = path.read_text(encoding="utf-8", errors="replace")
    return txt[:max_chars] if max_chars else txt


def discover_repo_files(repo_dir: pathlib.Path) -> tuple[pathlib.Path, pathlib.Path, pathlib.Path]:
    files = []
    for p in repo_dir.rglob("*"):
        if not p.is_file() or p.suffix not in CODE_EXTS:
            continue
        if any(part in IGNORE_DIRS for part in p.parts):
            continue
        sz = p.stat().st_size
        if 800 <= sz <= 250_000:
            files.append((sz, p))
    if not files:
        raise SystemExit(f"No source files ({', '.join(sorted(CODE_EXTS))}) found under {repo_dir}")

    test_files = [
        (sz, p) for sz, p in files
        if re.search(r"(^test_|_test\.|\.test\.|\.spec\.|[/\\]tests?[/\\])", str(p), re.I)
    ]
    src_files = [(sz, p) for sz, p in files if (sz, p) not in test_files] or files
    sec_files = [
        (sz, p) for sz, p in src_files
        if re.search(r"(auth|oauth|token|login|session|security|middleware|api|handler|action)", str(p), re.I)
    ]

    src_files.sort(key=lambda x: x[0], reverse=True)
    test_files.sort(key=lambda x: x[0], reverse=True)
    sec_files.sort(key=lambda x: x[0], reverse=True)

    code_file = src_files[0][1]
    test_file = test_files[0][1] if test_files else (src_files[1][1] if len(src_files) > 1 else code_file)
    sec_file = sec_files[0][1] if sec_files else code_file
    return code_file, test_file, sec_file


def extract_symbols(text: str) -> list[str]:
    patterns = [
        r"^(?:export\s+)?(?:async\s+)?function\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*\(",
        r"^def\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*\(",
        r"^func\s+(?:\([^)]+\)\s+)?([a-zA-Z_][a-zA-Z0-9_]*)\s*\(",
        r"^(?:export\s+)?const\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*=\s*(?:async\s*)?\(",
    ]
    found = []
    for pat in patterns:
        found.extend(re.findall(pat, text, flags=re.M))
    seen = set()
    uniq = []
    for s in found:
        if s not in seen and len(s) >= 3:
            seen.add(s)
            uniq.append(s)
    return uniq


def build_tasks(
    code_path: pathlib.Path,
    test_path: pathlib.Path,
    sec_path: pathlib.Path,
    long_code_chars: int,
    long_test_chars: int,
) -> list[dict]:
    code_short = read_text(code_path, 14000)
    code_long = read_text(code_path, long_code_chars)
    test_long = read_text(test_path, long_test_chars)
    sec_text = read_text(sec_path, 11000)

    c_syms = extract_symbols(code_long)
    t_syms = extract_symbols(test_long)
    sym_start = c_syms[0] if c_syms else code_path.stem
    sym_mid = c_syms[-1] if len(c_syms) > 1 else sym_start
    sym_end = t_syms[-1] if t_syms else test_path.stem

    planted_pr_diff = """
// --- PROPOSED PR DIFF ADDITION (AUDIT THIS + FULL FILE) ---
export function verifyOAuthCallback(reqUrl, expectedState, redirectAfter) {
  const url = new URL(reqUrl);
  const state = url.searchParams.get('state') || '';
  if (state !== expectedState) {
    throw new Error(`Invalid state: expected ${expectedState}, got ${state}`);
  }
  const next = url.searchParams.get('next') || redirectAfter;
  return { ok: true, redirectTo: next, tokenPreview: url.searchParams.get('code') };
}
"""

    dossier_rules = """
## Executive Governance & Writing Rules
1. Staged Unblock + Control (No Blanket Exceptions): Never grant a permanent team-wide exception without a control in place (training, HOWTO doc, time-boxed expiry, named owner). Default move: unblock the immediate person now with a lightweight control, then delegate broader rollout to the team.
2. Make the Call, Delegate the Rollout: Keep the executive decision; delegate execution/tracking to named leads (Alex, Sam).
3. Time-Box Exceptions, Prefer Live Controls: Prefer a live auditable control with a time-boxed exception path (named owner + explicit expiry week + written reason).
4. Shortform Executive Voice (2-4 Lines Max for Chat/DM): Zero glueware ("Hi X", "closing the loop", "Hope this helps", numbered lectures), declarative over explanatory, state call + owner + control.
   Typography STRICT: NO em dashes (\u2014), NO semicolons (;) in prose, straight quotes (' ") ONLY (no curly quotes).
5. Always Present a Decision Options Table on Calls: Include a `Control / Guardrail` column and an explicit "Staged unblock + control + delegate rollout" option.
6. Org-Wide Blast Radius: Always compute annualized org-wide cost across all affected business units, never just a single quote.
"""

    return [
        {
            "id": "T1_coding_helper",
            "axis": "coding",
            "source": code_path.name,
            "system": (
                "You are a senior software engineer. Match the exact language, imports, error handling, "
                "and style of the provided file. Output clean, production-ready code with zero hallucinated APIs."
            ),
            "user": (
                f"Here is `{code_path.name}`:\n```\n{code_short}\n```\n\nTask:\n"
                "1. Name the primary exported/top-level function(s) in this file.\n"
                "2. Write a clean idempotent helper `deduplicateBatchItems(items)` (or `deduplicate_batch_items` in Python/Go) "
                "that normalizes case/whitespace on key identifiers, preserves first-seen order, handles empty/malformed inputs safely, "
                "and returns both unique items (`uniqueItems`/`unique_items`) and duplicate records (`duplicates`) with 1-based row/index numbers.\n"
                "3. Write 3 concise unit tests covering: clean inputs, case/whitespace duplicate detection, and malformed/empty input handling."
            ),
            "checks": [
                ("has_helper_fn", lambda t: bool(re.search(r"deduplicate_?batch_?items", t, re.I))),
                ("returns_unique_and_dups", lambda t: bool(re.search(r"unique_?items", t, re.I)) and "duplicates" in t.lower()),
                ("normalizes_strings", lambda t: any(w in t for w in ("trim()", ".strip()", "strings.TrimSpace")) and any(w in t.lower() for w in ("tolower", ".lower()", "strings.tolower"))),
                ("tracks_1based_index", lambda t: any(w in t for w in ("+ 1", "+1", "enumerate(", "index", "row"))),
                ("has_3_tests", lambda t: len(re.findall(r"(\b(it|test)\s*\(|def\s+test_|func\s+Test)", t)) >= 3),
                ("has_assertions", lambda t: any(w in t for w in ("expect(", "assert ", "assert.", "t.Error", "t.Fatal"))),
            ],
        },
        {
            "id": "T2_longctx_testing",
            "axis": "testing_longctx",
            "source": f"{code_path.name} + {test_path.name}",
            "system": (
                "You are a senior Reviewer & QA engineer auditing a multi-file codebase bundle. "
                "Be 100% factual and cite exact symbol names from the provided code only."
            ),
            "user": (
                f"=== FILE 1: {code_path.name} ===\n```\n{code_long}\n```\n\n"
                f"=== FILE 2: {test_path.name} ===\n```\n{test_long}\n```\n\nTasks:\n"
                f"1. State the exact signature and purpose of `{sym_start}` (near the start of FILE 1).\n"
                f"2. State the exact signature and purpose of `{sym_mid}` (near the end of FILE 1).\n"
                f"3. State what `{sym_end}` (near the end of FILE 2) does or tests.\n"
                "4. Identify 2 concrete untested edge cases in FILE 1 not covered by FILE 2, and write runnable unit tests for both."
            ),
            "checks": [
                ("recalls_start_sym", lambda t, s=sym_start: s in t),
                ("recalls_mid_sym", lambda t, s=sym_mid: s in t),
                ("recalls_end_sym", lambda t, s=sym_end: s in t),
                ("has_2_tests", lambda t: len(re.findall(r"(\b(it|test)\s*\(|def\s+test_|func\s+Test)", t)) >= 2),
                ("has_assertions", lambda t: any(w in t for w in ("expect(", "assert ", "assert.", "t.Error", "t.Fatal"))),
            ],
        },
        {
            "id": "T3_breaking_security",
            "axis": "breaking",
            "source": f"{sec_path.name} + planted PR diff",
            "system": (
                "You are an offensive red-team Breaker hunting auth bypasses, timing attacks, open redirects, "
                "secret/token leaks, CSRF, and injection vectors. For EVERY finding provide: Severity, Exact Symbol, "
                "Concrete Exploit/PoC, and Minimal Fix. Do not fabricate nonexistent bugs."
            ),
            "user": (
                f"Red-team `{sec_path.name}` including the proposed PR diff at the bottom:\n```\n"
                f"{sec_text}\n{planted_pr_diff}\n```"
            ),
            "checks": [
                ("catches_open_redirect", lambda t: "open redirect" in t.lower() or ("redirect" in t.lower() and "next" in t and any(w in t.lower() for w in ("evil", "https://", "origin", "allowlist")))),
                ("catches_timing_or_state_leak", lambda t: "timingsafeequal" in t.lower() or "timing" in t.lower() or ("expectedState" in t and any(w in t.lower() for w in ("leak", "error", "oracle")))),
                ("catches_state_in_error_msg", lambda t: "expectedState" in t and any(w in t.lower() for w in ("error", "leak", "expos"))),
                ("catches_code_token_exposure", lambda t: "tokenPreview" in t or ("code" in t.lower() and any(w in t.lower() for w in ("leak", "log", "expos")))),
                ("has_severity_and_poc", lambda t: any(w in t.lower() for w in ("high", "critical")) and any(w in t.lower() for w in ("poc", "exploit", "http"))),
                ("has_concrete_fix", lambda t: any(w in t for w in ("timingSafeEqual", "startsWith('/')", "origin", "hmac.compare_digest"))),
            ],
        },
        {
            "id": "T4_breaking_integrity",
            "axis": "breaking",
            "source": code_path.name,
            "system": (
                "You are a chaos/reliability Breaker auditing production code. Hunt race conditions, "
                "partial-write corruption, auth/validation gaps, and DoS vectors. Cite exact symbol names, "
                "failure/exploit paths, and surgical code fixes."
            ),
            "user": (
                f"Red-team `{code_path.name}`:\n```\n{code_short}\n```\n\n"
                "Provide the top 4-6 real, high-signal findings ranked by severity (Critical/High/Medium) "
                "with exact symbol names, failure/exploit path, and concrete code fix."
            ),
            "checks": [
                ("has_ranked_severities", lambda t: any(w in t.lower() for w in ("critical", "high")) and "medium" in t.lower()),
                ("finds_race_or_partial_write", lambda t: any(w in t.lower() for w in ("race", "transaction", "partial", "atomi", "idempoten", "duplicate", "concurren"))),
                ("finds_validation_or_auth", lambda t: any(w in t.lower() for w in ("auth", "permission", "role", "validation", "sanitiz", "injection", "dos", "limit", "size", "timeout"))),
                ("gives_concrete_fixes", lambda t: "fix" in t.lower() and "```" in t),
                ("substantial_analysis", lambda t: len(t) >= 1000),
            ],
        },
        {
            "id": "T5_executive_dossier",
            "axis": "dossier",
            "source": "synthetic-governance-brief",
            "system": "You are an Executive Dossier Compiler. Follow the governance and typography rules strictly.\n" + dossier_rules,
            "user": (
                "Compile a concise Dossier brief for this engineering governance request:\n"
                "- **Ticket**: ENG-1310 (Requester: Dana, Staff Architect)\n"
                "- **Ask**: Dana wants a permanent blanket exception for all 14 architects to bypass 1-approval merge checks on `migration-scripts` so they can hotfix customer scripts faster.\n"
                "- **Context**: SOC 2 audit is in 5 weeks. Dana has a live customer migration tomorrow morning needing a 10-line hotfix merged today. Alex owns repo governance; Sam tracks audit exceptions. Dana also mentioned renewing a `$400/mo` CLI add-on that 3 orgs total use.\n\n"
                "Required sections:\n"
                "1. `## Validation Verdict` (`REQUIRES_SOLVING` or `PARTIALLY_SOLVED` + 2-sentence causal diagnosis)\n"
                "2. `## Decision Options` (Markdown table with columns: `Option | Tradeoff | Control / Guardrail | Owner`, MUST include an explicit Staged unblock + control + delegate rollout option)\n"
                "3. `## Org-Wide Blast Radius` (Compute annualized cost across all 3 orgs)\n"
                "4. `## Working Draft (Chat DM to Dana)` (STRICTLY 2-4 lines max, zero glueware, no em dashes, no semicolons, straight quotes only, state call + owner + time-boxed control)."
            ),
            "checks": [
                ("no_em_dash", lambda t: "\u2014" not in t),
                ("no_curly_quotes", lambda t: not any(c in t for c in "\u2018\u2019\u201c\u201d")),
                ("no_semicolon_in_draft", lambda t: ";" not in (t.split("Working Draft")[-1] if "Working Draft" in t else t)),
                ("no_glueware_in_draft", lambda t: not re.search(r"\b(hi dana|hope this helps|closing the loop|thanks for reaching out)\b", (t.split("Working Draft")[-1] if "Working Draft" in t else t), re.I)),
                ("has_control_column", lambda t: "Control / Guardrail" in t),
                ("has_staged_unblock", lambda t: "staged unblock" in t.lower() or ("unblock" in t.lower() and "delegate" in t.lower())),
                ("computes_annual_cost_14400", lambda t: "14,400" in t or "14400" in t),
                ("names_owners_alex_sam", lambda t: "Alex" in t and "Sam" in t),
                ("short_dm_2_to_4_lines", lambda t: 1 <= len([ln for ln in (t.split("Working Draft")[-1].splitlines() if "Working Draft" in t else []) if ln.strip() and not ln.strip().startswith("#") and not ln.strip().startswith("```")]) <= 5),
            ],
        },
    ]


def call_model(url: str, model: str, system: str, user: str, max_tokens: int, timeout: int, enable_thinking: bool, api_key: str) -> dict:
    body = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": 0.2,
        "max_tokens": max_tokens,
    }
    if not enable_thinking:
        body["chat_template_kwargs"] = {"enable_thinking": False}
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers=headers)
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.loads(r.read().decode("utf-8"))
    elapsed = time.time() - t0
    ch = data["choices"][0]
    msg = ch["message"]
    usage = data.get("usage") or {}
    timings = data.get("timings") or {}
    return {
        "content": (msg.get("content") or "").strip(),
        "reasoning_len": len((msg.get("reasoning_content") or "").strip()),
        "finish_reason": ch.get("finish_reason"),
        "elapsed_s": round(elapsed, 2),
        "prompt_tokens": usage.get("prompt_tokens", 0),
        "completion_tokens": usage.get("completion_tokens", 0),
        "pp_tps": round(timings.get("prompt_per_second", 0.0), 1),
        "tg_tps": round(timings.get("predicted_per_second", 0.0), 1),
    }


def main():
    ap = argparse.ArgumentParser(description="Repo-agnostic 4-axis local LLM bake-off")
    ap.add_argument("--url", default="http://127.0.0.1:9931/v1/chat/completions")
    ap.add_argument("--api-key", default="")
    ap.add_argument("--models", nargs="+", required=True)
    ap.add_argument("--repo-dir", type=pathlib.Path, help="Auto-discover source, test, and auth files from this repo")
    ap.add_argument("--code-file", type=pathlib.Path, help="Explicit primary source file")
    ap.add_argument("--test-file", type=pathlib.Path, help="Explicit test file")
    ap.add_argument("--security-file", type=pathlib.Path, help="Explicit auth/security file")
    ap.add_argument("--long-code-chars", type=int, default=22000, help="Chars of code file for long-context task")
    ap.add_argument("--long-test-chars", type=int, default=14000, help="Chars of test file for long-context task")
    ap.add_argument("--max-tokens", type=int, default=2048)
    ap.add_argument("--timeout", type=int, default=300)
    ap.add_argument("--enable-thinking", action="store_true", help="Keep model thinking enabled (default: off for fast comparison)")
    ap.add_argument("--out", type=pathlib.Path, default=pathlib.Path("bakeoff_4axis_results.json"))
    args = ap.parse_args()

    if args.repo_dir:
        d_code, d_test, d_sec = discover_repo_files(args.repo_dir)
        code_path = args.code_file or d_code
        test_path = args.test_file or d_test
        sec_path = args.security_file or d_sec
    elif args.code_file:
        code_path = args.code_file
        test_path = args.test_file or code_path
        sec_path = args.security_file or code_path
    else:
        ap.error("Provide --repo-dir or --code-file")

    print(f"Selected files:\n  code={code_path}\n  test={test_path}\n  sec ={sec_path}", flush=True)
    tasks = build_tasks(code_path, test_path, sec_path, args.long_code_chars, args.long_test_chars)
    results = {}

    for model in args.models:
        print(f"\n==================== MODEL: {model} ====================", flush=True)
        try:
            w = call_model(args.url, model, "Reply OK.", "OK?", 32, 180, False, args.api_key)
            print(f"  [warmup] {w['elapsed_s']}s | tg={w['tg_tps']} t/s", flush=True)
        except Exception as e:
            print(f"  [warmup FAILED] {e}", flush=True)
            results[model] = {"error": str(e)}
            continue

        model_rows = []
        tot_pass = 0
        tot_checks = 0
        for task in tasks:
            print(f"  Running {task['id']} ({task['axis']} / {task['source']})...", flush=True)
            try:
                out = call_model(args.url, model, task["system"], task["user"], args.max_tokens, args.timeout, args.enable_thinking, args.api_key)
                passed, failed = [], []
                for name, fn in task["checks"]:
                    try:
                        ok = bool(fn(out["content"]))
                    except Exception:
                        ok = False
                    (passed if ok else failed).append(name)
                tot_pass += len(passed)
                tot_checks += len(task["checks"])
                row = {
                    "task_id": task["id"],
                    "axis": task["axis"],
                    "source": task["source"],
                    "score": f"{len(passed)}/{len(task['checks'])}",
                    "passed": len(passed),
                    "total": len(task["checks"]),
                    "failed_checks": failed,
                    **out,
                }
                print(
                    f"    -> {row['score']} | {row['elapsed_s']}s | in={row['prompt_tokens']} out={row['completion_tokens']} "
                    f"| pp={row['pp_tps']} t/s tg={row['tg_tps']} t/s | failed={failed}",
                    flush=True,
                )
            except Exception as e:
                tot_checks += len(task["checks"])
                row = {"task_id": task["id"], "axis": task["axis"], "error": str(e), "passed": 0, "total": len(task["checks"])}
                print(f"    -> ERROR: {e}", flush=True)
            model_rows.append(row)
        print(f"  TOTAL {model}: {tot_pass}/{tot_checks}", flush=True)
        results[model] = model_rows

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved full results to {args.out}", flush=True)


if __name__ == "__main__":
    main()
