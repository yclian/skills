#!/usr/bin/env python3
"""Read-only health, security, skill-bloat, and latency auditor for Hermes Agent bots.

Inspects a Hermes home directory (~/.hermes) and all profiles under profiles/<name>/.
NEVER prints secret values (tokens, API keys). Safe to run on Linux or Windows hosts.
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import sys
from typing import Any


SLOW_TURN_SECONDS = 60.0
HIGH_API_CALLS = 3
SECONDARY_SKILL_WARN = 15

RESPONSE_RE = re.compile(
    r"response ready:.*?time=(?P<time>[0-9.]+)s\s+api_calls=(?P<calls>\d+)"
)


def parse_env_keys(env_path: pathlib.Path) -> dict[str, str]:
    """Parse non-secret metadata keys from .env; redact all token/key values."""
    result: dict[str, str] = {}
    if not env_path.exists():
        return result
    safe_keys = {
        "TELEGRAM_ALLOWED_USERS",
        "TELEGRAM_HOME_CHANNEL",
        "GATEWAY_ALLOW_ALL_USERS",
    }
    for raw in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip()
        if k in safe_keys:
            result[k] = v
        elif k == "TELEGRAM_BOT_TOKEN":
            result[k] = f"<set len={len(v)}>" if v else "<empty>"
    return result


def count_active_skills(profile_dir: pathlib.Path) -> int:
    sdir = profile_dir / "skills"
    if not sdir.exists():
        return 0
    count = 0
    for sk in sdir.rglob("SKILL.md"):
        rel_parts = sk.parent.relative_to(sdir).parts
        if any(part.startswith(".") for part in rel_parts):
            continue
        count += 1
    return count


def inspect_recent_slow_turns(profile_dir: pathlib.Path, tail_lines: int = 200) -> list[tuple[float, int]]:
    log_path = profile_dir / "logs" / "gateway.log"
    if not log_path.exists():
        return []
    lines = log_path.read_text(encoding="utf-8", errors="ignore").splitlines()[-tail_lines:]
    flagged: list[tuple[float, int]] = []
    for line in lines:
        m = RESPONSE_RE.search(line)
        if not m:
            continue
        secs = float(m.group("time"))
        calls = int(m.group("calls"))
        if secs >= SLOW_TURN_SECONDS or calls > HIGH_API_CALLS:
            flagged.append((secs, calls))
    return flagged


def audit_profile(name: str, pdir: pathlib.Path, is_default: bool) -> dict[str, Any]:
    findings: list[str] = []
    env_info = parse_env_keys(pdir / ".env")
    cfg_path = pdir / "config.yaml"
    cfg_txt = cfg_path.read_text(encoding="utf-8", errors="ignore") if cfg_path.exists() else ""

    # Security checks
    if env_info.get("GATEWAY_ALLOW_ALL_USERS", "").lower() == "true":
        findings.append("CRITICAL: GATEWAY_ALLOW_ALL_USERS=true (open to any user)")
    if not env_info.get("TELEGRAM_ALLOWED_USERS"):
        findings.append("WARN: TELEGRAM_ALLOWED_USERS is unset")
    if "TELEGRAM_BOT_TOKEN" not in env_info or env_info["TELEGRAM_BOT_TOKEN"] == "<empty>":
        findings.append("WARN: TELEGRAM_BOT_TOKEN missing in .env")
    pair_dir = pdir / "pairing"
    paired = [p.name for p in pair_dir.iterdir()] if pair_dir.exists() else []
    if paired:
        findings.append(f"INFO: {len(paired)} item(s) in pairing/: {paired}")

    # Config & layout checks
    if not is_default:
        if "platforms:" not in cfg_txt:
            findings.append("WARN: no 'platforms:' block in config.yaml (--clone strips it)")
        if "command_menu:" not in cfg_txt:
            findings.append("INFO: telegram command_menu not capped (defaults to 60 commands)")
        if not (pdir / ".no-bundled-skills").exists():
            findings.append("INFO: missing .no-bundled-skills marker (hermes update may re-seed 80+ skills)")
        scripts_path = pdir / "scripts"
        if not scripts_path.exists():
            findings.append("INFO: scripts/ missing (symlink to ~/.hermes/scripts if using cron --script)")

    # Skill bloat check
    skill_count = count_active_skills(pdir)
    if not is_default and skill_count > SECONDARY_SKILL_WARN:
        findings.append(f"WARN: {skill_count} active skills (consider pruning to <={SECONDARY_SKILL_WARN})")

    # SOUL.md shortcut check
    soul_path = pdir / "SOUL.md"
    soul_txt = soul_path.read_text(encoding="utf-8", errors="ignore") if soul_path.exists() else ""
    if not is_default and "Fast Script Shortcuts" not in soul_txt:
        findings.append("INFO: SOUL.md has no 'Fast Script Shortcuts' section (risk of multi-turn exploration)")

    # Thinking-token starvation check (local qwen/thinking model at medium/high effort without max_tokens)
    if re.search(r"^\s*default:\s*qwen", cfg_txt, re.MULTILINE):
        if re.search(r"^\s*reasoning_effort:\s*(medium|high)\b", cfg_txt, re.MULTILINE):
            findings.append(
                "WARN: default model is local qwen with reasoning_effort medium/high "
                "(risk of <think> output-token starvation; lower to 'low' or raise max_tokens)"
            )
        if "max_tokens:" not in cfg_txt:
            findings.append(
                "INFO: no explicit max_tokens set for local qwen model "
                "(recommend max_tokens: 16384 under models.qwen)"
            )

    # Latency / tool-call check
    slow_turns = inspect_recent_slow_turns(pdir)
    if slow_turns:
        worst = max(slow_turns, key=lambda x: x[0])
        findings.append(
            f"WARN: {len(slow_turns)} slow/high-turn reply(s) in recent gateway.log "
            f"(worst: {worst[0]:.1f}s, {worst[1]} api_calls)"
        )

    return {
        "profile": name,
        "path": str(pdir),
        "skills": skill_count,
        "telegram_token": env_info.get("TELEGRAM_BOT_TOKEN", "<missing>"),
        "allowed_users_set": bool(env_info.get("TELEGRAM_ALLOWED_USERS")),
        "findings": findings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit Hermes Agent profiles for security, bloat, and latency.")
    parser.add_argument(
        "--hermes-home",
        default=os.environ.get("HERMES_HOME", os.path.expanduser("~/.hermes")),
        help="Path to root Hermes home directory (default: $HERMES_HOME or ~/.hermes)",
    )
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON")
    args = parser.parse_args()

    home = pathlib.Path(args.hermes_home).expanduser()
    if not home.exists():
        print(f"ERROR: Hermes home not found: {home}", file=sys.stderr)
        return 2

    gw_state_path = home / "gateway_state.json"
    gw_summary: dict[str, Any] = {}
    if gw_state_path.exists():
        try:
            raw = json.loads(gw_state_path.read_text(encoding="utf-8"))
            gw_summary = {
                "pid": raw.get("pid"),
                "state": raw.get("gateway_state"),
                "version": raw.get("code_version"),
                "served_profiles": raw.get("served_profiles", []),
                "platforms": {
                    k: v.get("state") for k, v in (raw.get("platforms") or {}).items()
                },
            }
        except Exception as exc:
            gw_summary = {"error": str(exc)}

    results = [audit_profile("default", home, is_default=True)]
    profiles_dir = home / "profiles"
    if profiles_dir.exists():
        for child in sorted(profiles_dir.iterdir()):
            if child.is_dir() and not child.name.startswith("."):
                results.append(audit_profile(child.name, child, is_default=False))

    if args.json:
        print(json.dumps({"gateway": gw_summary, "profiles": results}, indent=2))
        return 0

    print(f"=== Hermes Audit ({home}) ===")
    if gw_summary:
        print(
            f"Gateway: state={gw_summary.get('state')} pid={gw_summary.get('pid')} "
            f"version={gw_summary.get('version')} served={gw_summary.get('served_profiles')}"
        )
        print(f"Platforms: {gw_summary.get('platforms')}")
    else:
        print("Gateway: gateway_state.json not found")

    has_warn = False
    for r in results:
        print(
            f"\n[{r['profile']}] skills={r['skills']} token={r['telegram_token']} "
            f"allowed_users_set={r['allowed_users_set']}"
        )
        if not r["findings"]:
            print("  OK: no findings")
        for f in r["findings"]:
            if f.startswith(("CRITICAL:", "WARN:")):
                has_warn = True
            print(f"  - {f}")

    return 1 if has_warn else 0


if __name__ == "__main__":
    raise SystemExit(main())
