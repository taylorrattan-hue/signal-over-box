"""Every guardrail is tested on something it must stop and something it must allow."""

import importlib.util
import json
import re
import subprocess
import sys

import polars as pl
import pytest

from sob import POLICY, ROOT
from sob import chart_theme as theme

GUARD = ROOT / ".claude" / "hooks" / "guard.py"
SITE, PKG = POLICY["blocked_domains"][1], POLICY["blocked_packages"][0]


def guard(tool, raw=None, **args):
    """Run the hook the way Claude Code does. Returns deny, ask, or None."""
    payload = raw if raw is not None else json.dumps({"tool_name": tool, "tool_input": args})
    out = subprocess.run([sys.executable, str(GUARD)], input=payload.encode(), capture_output=True, check=True).stdout
    return json.loads(out)["hookSpecificOutput"]["permissionDecision"] if out.strip() else None


@pytest.mark.parametrize("domain", POLICY["blocked_domains"])
def test_blocked_sites(domain):
    assert guard("WebFetch", url=f"https://{domain}/x") == "deny"
    assert guard("WebFetch", url=f"https://WWW.{domain.upper()}/x") == "deny"
    assert guard("Bash", command=f"curl https://www.{domain}/x") == "deny"


@pytest.mark.parametrize("url", [
    "https://www.nfl.com/news/x", "https://operations.nfl.com/", "https://overthecap.com/x",
    "https://notpff.com/", "https://www.espn.com/nfl/boxscore/_/gameId/1?ref=pff.com",
])
def test_ordinary_sites_are_allowed(url):
    assert guard("WebFetch", url=url) is None


def test_search_must_exclude_blocked_sites():
    assert guard("WebSearch", query="x") == "deny"
    assert guard("WebSearch", query="x", blocked_domains=POLICY["blocked_domains"]) is None
    assert guard("WebSearch", query="x", allowed_domains=["nfl.com"]) is None
    assert guard("WebSearch", query="x", allowed_domains=[SITE]) == "deny"


@pytest.mark.parametrize("loader", POLICY["blocked_loaders"])
def test_blocked_tables(loader):
    assert guard("Write", file_path="C:\\repo\\a.py", content=f"nfl.{loader}(2026)") == "deny"
    assert guard("PowerShell", command=f'uv run python -c "import nflreadpy as n; n.{loader}()"') == "deny"


def test_archived_package():
    assert guard("Write", file_path="/r/a.py", content=f"import {PKG} as nfl") == "deny"
    assert guard("Edit", file_path="/r/a.py", old_string="", new_string=f"from {PKG} import x") == "deny"
    assert guard("Bash", command="uv add nfl-data-py") == "deny"
    assert guard("Write", file_path="/r/a.py", content="import nflreadpy as nfl") is None


def test_reading_and_notes_are_allowed():
    assert guard("Bash", command=f"grep -rn {PKG} .") is None
    assert guard("Bash", command=f"grep x . && pip install {PKG}") == "deny"
    assert guard("Write", file_path="/r/posts/a.md", content=f"We do not use {SITE}.") is None
    assert guard("Bash", command="uv run sob league --hero KC") is None


def test_final_and_guardrail_edits_ask_the_human():
    assert guard("Bash", command="uv run sob league --title x --final") == "ask"
    assert guard("Edit", file_path="C:\\r\\.claude\\hooks\\guard.py", old_string="a", new_string="b") == "ask"
    assert guard("Write", file_path="/r/references/policy.json", content="{}") == "ask"


def test_broken_input_is_denied():
    assert guard("", raw="not json") == "deny"
    assert guard("", raw="{}") == "deny"
    ok = json.dumps({"tool_name": "Bash", "tool_input": {"command": "ls"}})
    assert guard("", raw="\ufeff" + ok) is None


def test_settings_match_the_policy():
    s = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
    for d in POLICY["blocked_domains"]:
        assert {f"WebFetch(domain:{d})", f"WebFetch(domain:*.{d})"} <= set(s["permissions"]["deny"])


def test_our_own_code_obeys_the_policy():
    banned = POLICY["blocked_packages"] + POLICY["blocked_loaders"] + POLICY["blocked_domains"]
    for f in (ROOT / "src").rglob("*.py"):
        assert not re.search("|".join(map(re.escape, banned)), f.read_text(encoding="utf-8")), f


def test_claude_md_stays_short():
    assert len((ROOT / "CLAUDE.md").read_text(encoding="utf-8").splitlines()) < 150


# --- chart checks ---

spec = importlib.util.spec_from_file_location("verify_output", ROOT / "scripts" / "verify_output.py")
vo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vo)
ROWS = pl.DataFrame({"team": ["KC"], "x": [1.0]})


def chart(tmp_path, size="wide", sources=("nflverse",), final=False):
    fig = theme.figure(size)
    theme.headline(fig, "Title", "Scope line — Weeks 1-16")
    return theme.save(fig, tmp_path / "c.png", ROWS, list(sources), final)


@pytest.mark.parametrize("size", list(theme.SIZES))
def test_saved_charts_pass_at_exact_size(tmp_path, size):
    p = chart(tmp_path, size, ("nflverse", "ftn"))
    assert vo.check(p) == []
    assert vo.read_png(p)[0] == theme.SIZES[size]
    assert vo.check(chart(tmp_path, size, final=True)) == []


def test_missing_or_empty_csv_blocks(tmp_path):
    p = chart(tmp_path)
    (tmp_path / "c.csv").write_text("team,x\n")
    assert any("no rows" in x for x in vo.check(p))
    (tmp_path / "c.csv").unlink()
    assert any("no matching" in x for x in vo.check(p))


def test_chart_saved_around_the_theme_blocks(tmp_path):
    fig = theme.figure("wide")
    fig.set_size_inches(5, 5)
    fig.savefig(tmp_path / "rogue.png")
    found = " ".join(vo.check(tmp_path / "rogue.png"))
    assert "size is" in found and "footer" in found and "csv" in found


def test_renaming_a_draft_blocks(tmp_path):
    p = chart(tmp_path).rename(tmp_path / "c.png")
    assert any("DRAFT stamp disagree" in x for x in vo.check(p))


def test_theme_refuses_bad_charts(tmp_path):
    with pytest.raises(ValueError):
        theme.save(theme.figure("wide"), tmp_path / "x.png", ROWS, ["nflverse"])  # no headline
    fig = theme.figure("wide")
    theme.headline(fig, "T", "S")
    with pytest.raises(ValueError):
        theme.save(fig, tmp_path / "x.png", ROWS, [])
