"""Flags banned phrases in a draft. The list lives in references/banned_phrases.txt."""

from __future__ import annotations

import re

from . import ROOT


def banned() -> list[str]:
    text = (ROOT / "references" / "banned_phrases.txt").read_text(encoding="utf-8")
    return [s.strip() for s in text.splitlines() if s.strip() and not s.startswith("#")]


def lint(text: str, phrases: list[str] | None = None) -> list[tuple[int, str]]:
    """Return (line number, phrase). Lines starting with `re:` in the list are regex."""
    hits = []
    for n, line in enumerate(text.replace("’", "'").splitlines(), 1):
        for p in phrases if phrases is not None else banned():
            pattern = p[3:].strip() if p.startswith("re:") else rf"\b{re.escape(p)}"
            if re.search(pattern, line, re.IGNORECASE):
                hits.append((n, p))
    return hits
