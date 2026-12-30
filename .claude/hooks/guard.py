"""PreToolUse hook. Reads one tool call on stdin and denies, asks, or stays silent.

Standard library only, so it runs before the project is installed. The lists live in
references/policy.json. Any error denies the call, because a broken guard must not
let things through.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path, PurePath
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
CODE = {".py", ".ipynb", ".toml", ".r", ".rmd", ".qmd", ".ps1", ".sh", ".js"}
PROTECTED = (".claude/hooks/", ".claude/settings.json", "references/policy.json", "scripts/verify_output.py")
READ_ONLY = re.compile(r"^\s*(grep|rg|cat|head|tail|git (diff|log|show|status|commit)|findstr|select-string|get-content|type)\b", re.I)


def answer(decision: str, reason: str) -> None:
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": decision, "permissionDecisionReason": reason,
    }}))


def host_blocked(host: str, domains: list[str]) -> str | None:
    host = host.lower().strip().rstrip(".").removeprefix("*.")
    return next((d for d in domains if host == d or host.endswith("." + d)), None)


def scan(text: str, policy: dict) -> str | None:
    """First banned thing named in code or a command."""
    for d in policy["blocked_domains"]:
        if re.search(rf"(?<![\w-]){re.escape(d)}(?![\w-])", text, re.I):
            return f"{d} is a blocked site. Its terms or our rules do not allow automated use."
    for p in policy["blocked_packages"]:
        if re.search(rf"(?<![\w-]){re.escape(p)}(?![\w-])", text, re.I):
            return f"{p} is archived and blocked. Use nflreadpy."
    for f in policy["blocked_loaders"]:
        if re.search(rf"\b{re.escape(f)}\b", text):
            return (f"{f} is blocked: nflverse gets that table from Pro Football Reference, and we are "
                    "waiting on permission. For draft history use sob.data.draft_history (2008 on).")
    return None


def judge(tool: str, args: dict, policy: dict) -> tuple[str, str] | None:
    domains = policy["blocked_domains"]
    if tool == "WebFetch":
        hit = host_blocked(urlsplit(args.get("url", "")).hostname or "", domains)
        if hit:
            return "deny", f"{hit} is a blocked site. Find another source, or ask the user to open it themselves."

    elif tool == "WebSearch":
        allowed = args.get("allowed_domains") or []
        if allowed:
            hit = next((h for a in allowed if (h := host_blocked(a, domains))), None)
            return ("deny", f"{hit} is a blocked site. Take it out of allowed_domains.") if hit else None
        missing = [d for d in domains if d not in (args.get("blocked_domains") or [])]
        if missing:
            return "deny", "Search again with blocked_domains set to: " + json.dumps(domains)

    elif tool in ("Bash", "PowerShell"):
        cmd = args.get("command", "")
        for part in re.split(r"&&|\|\||;|\||\n", cmd):
            if not READ_ONLY.match(part) and (why := scan(part, policy)):
                return "deny", why
        if re.search(r"\bsob\b.*--final\b", cmd):
            return "ask", "This removes the DRAFT stamp. Say yes only if you checked the box-score numbers yourself."

    elif tool in ("Write", "Edit", "NotebookEdit"):
        path = PurePath(args.get("file_path") or args.get("notebook_path") or "").as_posix().replace("\\", "/")
        if any(p in path for p in PROTECTED):
            return "ask", "This file is part of the guardrails. Approve only if you meant to change the rules."
        if PurePath(path).suffix.lower() in CODE:
            text = args.get("content") or args.get("new_string") or args.get("new_source") or ""
            if why := scan(text, policy):
                return "deny", why
    return None


def main() -> None:
    try:
        # utf-8-sig copes with the byte-order mark some Windows shells add.
        call = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
        policy = json.loads((ROOT / "references" / "policy.json").read_text(encoding="utf-8"))
        verdict = judge(call["tool_name"], call["tool_input"], policy)
    except Exception as e:  # noqa: BLE001
        verdict = "deny", f"The guard hook failed ({type(e).__name__}: {e}). Fix it before going on."
    if verdict:
        answer(*verdict)


if __name__ == "__main__":
    main()
