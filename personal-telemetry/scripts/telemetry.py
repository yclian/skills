#!/usr/bin/env python3
"""
personal-telemetry: Agnostic, stdlib-only Git & personal observability CLI.

Subcommands:
  init      Scaffold telemetry.yaml (if missing) and initialize local SQLite DB.
  scan-git  Scan configured repos by author_emails, classify diffs into
            code / tests / docs / skills, and upsert to SQLite or emit JSONL.
  report    Render a Markdown executive summary directly from SQLite (no Grafana required).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

# File-path classification rules (evaluated in priority order: ignore -> skills -> tests -> docs -> code)
IGNORE_DIR_PARTS = {
    "node_modules",
    "dist",
    "build",
    ".next",
    ".nuxt",
    ".venv",
    "venv",
    "__pycache__",
    "vendor",
    ".state",
    ".cache",
    "coverage",
    ".pytest_cache",
}
IGNORE_FILENAMES = {
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    "cargo.lock",
    "poetry.lock",
    "uv.lock",
    "composer.lock",
    "gemfile.lock",
    "go.sum",
}
SKILL_FILENAMES = {"skill.md", "agents.md", "soul.md", "claude.md"}
CODE_EXTS = {
    ".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs",
    ".rs", ".go", ".java", ".kt", ".rb", ".php", ".cs", ".cpp", ".c", ".h",
    ".sql", ".sh", ".bash", ".zsh", ".ps1", ".psm1",
    ".yaml", ".yml", ".toml", ".tf", ".hcl", ".svelte", ".vue", ".css", ".html",
}
CODE_FILENAMES = {"dockerfile", "makefile", "justfile"}
DOC_EXTS = {".md", ".mdx", ".rst", ".txt", ".adoc"}

PR_MERGE_RE = re.compile(
    r"^(Merge pull request #\d+|Merged in .+ \(pull request #\d+\)|.*\(#\d+\)$)",
    re.IGNORECASE,
)

SQLITE_SCHEMA = """
CREATE TABLE IF NOT EXISTS git_activity (
    repo TEXT NOT NULL,
    commit_sha TEXT NOT NULL,
    committed_at TEXT NOT NULL,
    domain TEXT NOT NULL,
    project_key TEXT NOT NULL,
    author_email TEXT NOT NULL,
    is_pr_merge INTEGER NOT NULL DEFAULT 0,
    code_added INTEGER NOT NULL DEFAULT 0,
    code_deleted INTEGER NOT NULL DEFAULT 0,
    tests_added INTEGER NOT NULL DEFAULT 0,
    tests_deleted INTEGER NOT NULL DEFAULT 0,
    docs_added INTEGER NOT NULL DEFAULT 0,
    docs_deleted INTEGER NOT NULL DEFAULT 0,
    skills_added INTEGER NOT NULL DEFAULT 0,
    skills_deleted INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (repo, commit_sha)
);
CREATE INDEX IF NOT EXISTS idx_git_activity_ts_domain
    ON git_activity (committed_at DESC, domain);
"""


def classify_file(rel_path: str) -> str | None:
    """Classify a repo-relative path into 'skills', 'tests', 'docs', 'code', or None (ignored)."""
    norm = rel_path.replace("\\", "/").strip("/")
    if not norm:
        return None
    parts = [p.lower() for p in norm.split("/")]
    filename = parts[-1]

    if any(p in IGNORE_DIR_PARTS for p in parts[:-1]):
        return None
    if filename in IGNORE_FILENAMES or filename.endswith(".min.js") or filename.endswith(".min.css"):
        return None

    # 1. Skills / agent prompts
    if (
        filename in SKILL_FILENAMES
        or "/skills/" in f"/{norm.lower()}/"
        or "/prompts/" in f"/{norm.lower()}/"
        or parts[0] in {"skills", "prompts"}
    ):
        return "skills"

    # 2. Tests / evals
    if (
        any(p in {"tests", "test", "__tests__", "evals"} for p in parts[:-1])
        or filename.startswith("test_")
        or ".test." in filename
        or ".spec." in filename
        or filename.endswith("_test.go")
        or filename.endswith("_test.py")
    ):
        return "tests"

    # 3. Docs
    ext = Path(filename).suffix.lower()
    if ext in DOC_EXTS or (len(parts) > 1 and parts[0] == "docs"):
        return "docs"

    # 4. Executable / infra code
    if ext in CODE_EXTS or filename in CODE_FILENAMES:
        return "code"

    return None


def _strip_yaml_comment(line: str) -> str:
    in_single = False
    in_double = False
    for idx, ch in enumerate(line):
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == "#" and not in_single and not in_double:
            return line[:idx]
    return line


def _parse_scalar(raw: str) -> Any:
    val = raw.strip()
    if not val:
        return ""
    if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
        return val[1:-1]
    low = val.lower()
    if low == "true":
        return True
    if low == "false":
        return False
    if low in {"null", "~"}:
        return None
    return val


def load_config(path: Path) -> dict[str, Any]:
    """Load telemetry config from JSON or YAML (uses PyYAML if installed, else stdlib fallback)."""
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".json":
        return json.loads(text)
    try:
        import yaml  # type: ignore

        return yaml.safe_load(text) or {}
    except ImportError:
        pass

    # Minimal indentation-based YAML subset parser for telemetry.example.yaml
    root: dict[str, Any] = {}
    stack: list[tuple[int, Any]] = [(-1, root)]
    lines = text.splitlines()
    for i, raw_line in enumerate(lines):
        cleaned = _strip_yaml_comment(raw_line).rstrip()
        if not cleaned.strip():
            continue
        indent = len(cleaned) - len(cleaned.lstrip(" "))
        stripped = cleaned.lstrip(" ")

        while len(stack) > 1 and indent <= stack[-1][0]:
            stack.pop()
        parent = stack[-1][1]

        if stripped.startswith("- "):
            item = _parse_scalar(stripped[2:])
            if isinstance(parent, list):
                parent.append(item)
            continue

        if ":" in stripped:
            key, rest = stripped.split(":", 1)
            key = key.strip().strip('"').strip("'")
            rest = rest.strip()
            if rest:
                if isinstance(parent, dict):
                    parent[key] = _parse_scalar(rest)
            else:
                # Peek next non-empty line to decide list vs dict
                next_is_list = False
                for nxt in lines[i + 1 :]:
                    nc = _strip_yaml_comment(nxt).strip()
                    if nc:
                        next_is_list = nc.startswith("- ")
                        break
                container: Any = [] if next_is_list else {}
                if isinstance(parent, dict):
                    parent[key] = container
                    stack.append((indent, container))
    return root


def discover_repos(cfg: dict[str, Any]) -> list[tuple[str, Path]]:
    """Return list of (domain, repo_path) pairs from config."""
    found: list[tuple[str, Path]] = []
    seen: set[Path] = set()
    domains = cfg.get("domains") or {}
    for domain, dcfg in domains.items():
        if not isinstance(dcfg, dict):
            continue
        excludes = {e.lower() for e in (dcfg.get("exclude_repos") or [])}
        for repo_str in dcfg.get("repos") or []:
            p = Path(os.path.expanduser(str(repo_str))).resolve()
            if (p / ".git").exists() and p not in seen and p.name.lower() not in excludes:
                seen.add(p)
                found.append((domain, p))
        for scan_str in dcfg.get("scan_dirs") or []:
            base = Path(os.path.expanduser(str(scan_str))).resolve()
            if not base.is_dir():
                continue
            for child in sorted(base.iterdir()):
                if not child.is_dir():
                    continue
                if child.name.lower() in excludes:
                    continue
                if (child / ".git").exists() and child not in seen:
                    seen.add(child)
                    found.append((domain, child))
    return found


def parse_git_log(
    raw_output: str,
    repo_name: str,
    domain: str,
    allowed_emails: set[str],
) -> list[dict[str, Any]]:
    """Parse `git log --numstat` output into git_activity row dicts."""
    rows: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None

    for line in raw_output.splitlines():
        if line.startswith("__COMMIT__|"):
            if current is not None:
                rows.append(current)
            parts = line.split("|", 4)
            if len(parts) < 5:
                current = None
                continue
            _, sha, iso_ts, email, subject = parts
            email_low = email.strip().lower()
            if allowed_emails and email_low not in allowed_emails:
                current = None
                continue
            current = {
                "repo": repo_name,
                "commit_sha": sha.strip(),
                "committed_at": iso_ts.strip(),
                "domain": domain,
                "project_key": repo_name.split("/")[-1].upper(),
                "author_email": email_low,
                "is_pr_merge": bool(PR_MERGE_RE.match(subject.strip())),
                "code_added": 0,
                "code_deleted": 0,
                "tests_added": 0,
                "tests_deleted": 0,
                "docs_added": 0,
                "docs_deleted": 0,
                "skills_added": 0,
                "skills_deleted": 0,
            }
            continue

        if current is None or not line.strip():
            continue

        num_parts = line.split("\t", 2)
        if len(num_parts) != 3:
            continue
        add_s, del_s, rel_path = num_parts
        if add_s == "-" or del_s == "-":
            continue  # binary file
        bucket = classify_file(rel_path)
        if not bucket:
            continue
        try:
            added = int(add_s)
            deleted = int(del_s)
        except ValueError:
            continue
        current[f"{bucket}_added"] += added
        current[f"{bucket}_deleted"] += deleted

    if current is not None:
        rows.append(current)
    return rows


def scan_repo(repo_path: Path, domain: str, days: int, allowed_emails: set[str]) -> list[dict[str, Any]]:
    since_arg = f"--since={days}.days"
    cmd = [
        "git",
        "-C",
        str(repo_path),
        "log",
        since_arg,
        "--numstat",
        "--date=iso-strict",
        "--format=__COMMIT__|%H|%aI|%ae|%s",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    if res.returncode != 0:
        return []
    return parse_git_log(res.stdout, repo_path.name, domain, allowed_emails)


def init_sqlite(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.executescript(SQLITE_SCHEMA)
    return conn


def upsert_sqlite(conn: sqlite3.Connection, rows: list[dict[str, Any]]) -> int:
    sql = """
    INSERT INTO git_activity (
        repo, commit_sha, committed_at, domain, project_key, author_email, is_pr_merge,
        code_added, code_deleted, tests_added, tests_deleted,
        docs_added, docs_deleted, skills_added, skills_deleted
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ON CONFLICT(repo, commit_sha) DO UPDATE SET
        committed_at=excluded.committed_at,
        domain=excluded.domain,
        project_key=excluded.project_key,
        is_pr_merge=excluded.is_pr_merge,
        code_added=excluded.code_added,
        code_deleted=excluded.code_deleted,
        tests_added=excluded.tests_added,
        tests_deleted=excluded.tests_deleted,
        docs_added=excluded.docs_added,
        docs_deleted=excluded.docs_deleted,
        skills_added=excluded.skills_added,
        skills_deleted=excluded.skills_deleted
    """
    with conn:
        for r in rows:
            conn.execute(
                sql,
                (
                    r["repo"],
                    r["commit_sha"],
                    r["committed_at"],
                    r["domain"],
                    r["project_key"],
                    r["author_email"],
                    1 if r["is_pr_merge"] else 0,
                    r["code_added"],
                    r["code_deleted"],
                    r["tests_added"],
                    r["tests_deleted"],
                    r["docs_added"],
                    r["docs_deleted"],
                    r["skills_added"],
                    r["skills_deleted"],
                ),
            )
    return len(rows)


def render_markdown_report(
    conn: sqlite3.Connection,
    days: int,
    include_docs: bool = True,
    include_skills: bool = True,
) -> str:
    cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    cur = conn.execute(
        """
        SELECT domain, repo, committed_at, is_pr_merge,
               code_added, code_deleted, tests_added, tests_deleted,
               docs_added, docs_deleted, skills_added, skills_deleted
        FROM git_activity
        WHERE committed_at >= ?
        """,
        (cutoff,),
    )
    rows = cur.fetchall()
    if not rows:
        return f"# Personal Telemetry Report (Last {days} Days)\n\nNo commits found in window.\n"

    by_domain: dict[str, dict[str, int]] = defaultdict(
        lambda: defaultdict(int)
    )
    hours_hist: dict[int, int] = defaultdict(int)

    for (
        domain, _repo, ts, is_pr,
        ca, cd, ta, td, da, dd, sa, sd,
    ) in rows:
        d = by_domain[domain]
        d["commits"] += 1
        d["prs"] += int(is_pr)
        d["code_add"] += ca
        d["code_del"] += cd
        d["tests_add"] += ta
        d["tests_del"] += td
        if include_docs:
            d["docs_add"] += da
            d["docs_del"] += dd
        if include_skills:
            d["skills_add"] += sa
            d["skills_del"] += sd
        try:
            dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
            hours_hist[dt.hour] += 1
        except ValueError:
            pass

    lines = [f"# Personal Telemetry Report (Last {days} Days)", ""]
    lines.append("| Domain | Commits | PR Merges | Code (+/-) | Tests (+/-) | Docs (+/-) | Skills (+/-) |")
    lines.append("| :--- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for domain in sorted(by_domain.keys()):
        d = by_domain[domain]
        lines.append(
            f"| **{domain}** | {d['commits']} | {d['prs']} "
            f"| +{d['code_add']}/-{d['code_del']} "
            f"| +{d['tests_add']}/-{d['tests_del']} "
            f"| +{d['docs_add']}/-{d['docs_del']} "
            f"| +{d['skills_add']}/-{d['skills_del']} |"
        )

    # Systems Code Determinism %
    if "Systems" in by_domain:
        s = by_domain["Systems"]
        exec_total = s["code_add"] + s["code_del"] + s["tests_add"] + s["tests_del"]
        prose_total = s["docs_add"] + s["docs_del"] + s["skills_add"] + s["skills_del"]
        denom = exec_total + prose_total
        det_pct = (100.0 * exec_total / denom) if denom > 0 else 0.0
        lines.extend(
            [
                "",
                f"**Systems Code Determinism:** `{det_pct:.1f}%` executable (`code + tests`) vs. `{100.0 - det_pct:.1f}%` prose (`docs + skills`).",
            ]
        )

    # Peak active hours
    if hours_hist:
        top_hours = sorted(hours_hist.items(), key=lambda kv: (-kv[1], kv[0]))[:5]
        hr_str = ", ".join(f"`{h:02d}:00` ({c})" for h, c in top_hours)
        late = sum(c for h, c in hours_hist.items() if h < 5)
        lines.append(f"**Peak Commit Hours (local offset):** {hr_str} · Late-night (00:00–04:59): `{late}` commits.")

    return "\n".join(lines) + "\n"


def get_db_path(cfg: dict[str, Any]) -> Path:
    raw = (cfg.get("storage") or {}).get(
        "sqlite_path", "~/.local/share/personal-telemetry/telemetry.db"
    )
    return Path(os.path.expanduser(str(raw)))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Agnostic Personal Telemetry CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", help="Scaffold telemetry.yaml and SQLite DB")
    p_init.add_argument("--config", type=Path, required=True)

    p_scan = sub.add_parser("scan-git", help="Scan configured git repos")
    p_scan.add_argument("--config", type=Path, required=True)
    p_scan.add_argument("--days", type=int, default=90)
    p_scan.add_argument("--format", choices=["sqlite", "jsonl"], default="sqlite")

    p_rep = sub.add_parser("report", help="Render Markdown executive report from SQLite")
    p_rep.add_argument("--config", type=Path, required=True)
    p_rep.add_argument("--days", type=int, default=30)
    p_rep.add_argument("--no-docs", action="store_true")
    p_rep.add_argument("--no-skills", action="store_true")

    args = parser.parse_args(argv)
    cfg_path = Path(os.path.expanduser(str(args.config)))

    if args.cmd == "init":
        template = Path(__file__).resolve().parent.parent / "telemetry.example.yaml"
        cfg_path.parent.mkdir(parents=True, exist_ok=True)
        if not cfg_path.exists():
            shutil.copyfile(template, cfg_path)
            print(f"Created config: {cfg_path}")
        else:
            print(f"Config already exists: {cfg_path}")
        cfg = load_config(cfg_path)
        db_path = get_db_path(cfg)
        conn = init_sqlite(db_path)
        conn.close()
        print(f"Initialized SQLite DB: {db_path}")
        return 0

    cfg = load_config(cfg_path)

    if args.cmd == "scan-git":
        allowed = {e.strip().lower() for e in (cfg.get("author_emails") or []) if str(e).strip()}
        repos = discover_repos(cfg)
        all_rows: list[dict[str, Any]] = []
        for domain, repo_path in repos:
            all_rows.extend(scan_repo(repo_path, domain, args.days, allowed))

        if args.format == "jsonl":
            for r in all_rows:
                print(json.dumps({"table": "git_activity", "row": r}, separators=(",", ":")))
            return 0

        conn = init_sqlite(get_db_path(cfg))
        count = upsert_sqlite(conn, all_rows)
        conn.close()
        print(f"Upserted {count} commits from {len(repos)} repos into {get_db_path(cfg)}")
        return 0

    if args.cmd == "report":
        conn = init_sqlite(get_db_path(cfg))
        md = render_markdown_report(
            conn,
            days=args.days,
            include_docs=not args.no_docs,
            include_skills=not args.no_skills,
        )
        conn.close()
        print(md, end="")
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
