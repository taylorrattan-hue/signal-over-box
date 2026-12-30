"""Data Briefs: verified numbers in Markdown. Numbers only, no argument and no prose."""

from __future__ import annotations

import polars as pl

from . import metrics, verify
from .data import SOURCES, Season, boxscore_link

NEXT = """## Next step

Brief ends here. `football-pro` adds context, Claude offers three angles, then stops and asks
for your raw 2 to 4 sentence take (.claude/rules/voice-editorial.md). No draft exists until you reply."""


def _num(v, spec: str) -> str:
    if v is None:
        return "n/a"
    return f"{v * 100:.1f}%" if spec == "pct" else format(v, spec)


def _record(r: dict, prefix: str = "") -> str:
    w, l, t = (r[f"{prefix}{k}"] for k in ("w", "l", "t"))
    return f"{w}-{l}" + (f"-{t}" if t else "")


def _table(header: list[str], rows: list[list[str]]) -> str:
    align = ["---"] + ["---:"] * (len(header) - 1)
    return "\n".join("| " + " | ".join(r) + " |" for r in [header, align, *rows])


def _checks(season: Season, game_ids: list[str] | None) -> tuple[bool, str]:
    ok, lines = verify.report(season, game_ids)
    body = "\n".join(l if l.startswith("  ") else f"- {l}" for l in lines)
    return ok, (
        f"## Automated checks: {'passed' if ok else 'FAILED, do not publish'}\n\n{body}\n\n"
        "These compare nflverse tables with each other, so they cannot catch an error at the source."
    )


def _human(games: list[dict], extra: str = "") -> str:
    items = "\n".join(
        f"- [ ] {g['game_id']}: {g['away_team']} {g['away_score']}, {g['home_team']} {g['home_score']} "
        f"({boxscore_link(g)})" for g in games
    )
    return ("## Human check: not done\n\nOpen the published box score and confirm every box-score number "
            f"you plan to use. EPA and other model outputs are estimates and will not appear there.{extra}\n\n{items}")


def _head(title: str, season: Season, sources: list[str], script: str = "all") -> str:
    credit = "; ".join(SOURCES[s] for s in sources)
    return (
        f"# {title}\n\nData {season.freshness}, nflverse play-by-play updated {season.updated}. "
        f"Plays: {metrics.SCRIPTS[script]}. Credit line: `Data: {credit}`"
    )


def league(season: Season, script: str = "all") -> tuple[bool, str]:
    df, r2 = metrics.record_vs_signal(season.finished, season.pbp, season.team_stats, script)
    rows = [[
        r["team"], _record(r), _num(r["net_epa"], "+.3f"), _num(r["signal_wins"], ".1f"), _num(r["gap"], "+.1f"),
        _record(r, "close_"), _num(r["point_diff"], "+d"), _num(r["to_margin"], "+d"),
        _num(r["st_epa"], "+.1f"), _num(r["st_rank"], "d"), _num(r["gap_st"], "+.1f"),
    ] for r in df.to_dicts()]
    ok, checks = _checks(season, None)

    ends = pl.concat([df.head(3), df.tail(3)])["team"].to_list()
    games = season.finished.filter(pl.col("home_team").is_in(ends) | pl.col("away_team").is_in(ends))
    last = games.filter(pl.col("week") == games["week"].max()).to_dicts()
    extra = (" Check the records of the teams you name against the official standings. "
             "Latest games for the three teams at each end are linked.")
    return ok, "\n\n".join([
        _head(f"Data Brief: record vs. signal, {season.season}", season, ["nflverse"], script),
        "## Record against play-by-play efficiency\n\n"
        "Signal wins: where a team's net EPA per play sits on the league's best-fit line against win percentage, "
        f"times games played. Gap: actual wins minus signal wins. R-squared {r2:.2f} across {df.height} teams. "
        "This describes the season so far and does not forecast it. "
        "ST EPA: season total on kickoffs, punts, field goals and extra points, never filtered for garbage time. "
        "It is not part of net EPA/play. Gap with ST: the gap when special teams EPA per game joins the fit. "
        "A second input always fits at least as well, so a smaller gap does not prove cause.",
        _table(["Team", "Record", "Net EPA/play", "Signal wins", "Gap", "One-score record", "Point diff", "TO margin", "ST EPA", "ST rank", "Gap with ST"], rows),
        checks, _human(last, extra), NEXT,
    ]) + "\n"


# label, column, format, True if higher is better for that unit (None = a tendency, not a grade)
OFFENSE = [
    ("EPA/play", "off_epa", "+.3f", True), ("Success rate", "off_success", "pct", True),
    ("Pass EPA", "off_pass_epa", "+.3f", True), ("Rush EPA", "off_rush_epa", "+.3f", True),
    ("Early-down EPA", "off_early_epa", "+.3f", True), ("Late-down EPA", "off_late_epa", "+.3f", True),
    ("Early-down pass rate", "off_early_pass_rate", "pct", None),
    ("Motion rate*", "off_motion_rate", "pct", None), ("Play-action rate*", "off_pa_rate", "pct", None),
    ("Play-action EPA*", "off_pa_epa", "+.3f", True), ("EPA vs. blitz*", "off_epa_vs_blitz", "+.3f", True),
]
DEFENSE = [
    ("EPA/play allowed", "def_epa", "+.3f", False), ("Success rate allowed", "def_success", "pct", False),
    ("Pass EPA allowed", "def_pass_epa", "+.3f", False), ("Rush EPA allowed", "def_rush_epa", "+.3f", False),
    ("Early-down EPA allowed", "def_early_epa", "+.3f", False), ("Late-down EPA allowed", "def_late_epa", "+.3f", False),
    ("Blitz rate*", "def_blitz_rate", "pct", None), ("EPA allowed when blitzing*", "def_epa_blitzing", "+.3f", False),
    ("8+ box rate on runs*", "def_stacked_box_rate", "pct", None),
]


def _ranked(df: pl.DataFrame, team: str, spec: list) -> list[list[str]]:
    me = df.filter(pl.col("team") == team).to_dicts()[0]
    out = []
    for label, col, fmt, high in spec:
        v = me[col]
        better = (pl.col(col) < v) if high is False else (pl.col(col) > v)
        rank = "n/a" if v is None else str(df.filter(better).height + 1)
        out.append([label, _num(v, fmt), rank])
    return out


def matchup(season: Season, away: str, home: str, script: str = "all") -> tuple[bool, str]:
    """Season profiles for both teams, laid out unit against unit."""
    eff = metrics.team_efficiency(season.pbp, script).join(
        metrics.charting_profile(season.ftn, season.pbp, script), on="team", how="left"
    )
    known = set(eff["team"])
    for t in (away, home):
        if t not in known:
            raise SystemExit(f"Unknown team {t!r}. Use one of: {', '.join(sorted(known))}")
    recs = {r["team"]: r for r in metrics.records(season.finished).to_dicts()}
    tos = dict(metrics.turnover_margin(season.team_stats).iter_rows())

    def pair(off: str, deff: str) -> str:
        n = eff.height
        note = f"Rank out of {n}, 1 = best for that unit. For rates that are tendencies, 1 = most often."
        return "\n\n".join([
            f"## {off} offense vs. {deff} defense\n\n{note}",
            _table([f"{off} offense", "Value", "Rank"], _ranked(eff, off, OFFENSE)),
            _table([f"{deff} defense", "Value", "Rank"], _ranked(eff, deff, DEFENSE)),
        ])

    overview = _table(["Team", "Record", "One-score record", "Point diff", "TO margin"], [
        [t, _record(recs[t]), _record(recs[t], "close_"), _num(recs[t]["point_diff"], "+d"), _num(tos.get(t), "+d")]
        for t in (away, home)
    ])

    qbs = season.ngs_passing.filter(pl.col("team_abbr").is_in([away, home]) & (pl.col("week") > 0))
    w = pl.col("attempts")
    qb = (
        qbs.group_by("team_abbr", "player_display_name")
        .agg(
            w.sum().alias("att"),
            ((pl.col("avg_time_to_throw") * w).sum() / w.sum()).alias("ttt"),
            ((pl.col("avg_intended_air_yards") * w).sum() / w.sum()).alias("iay"),
            ((pl.col("completion_percentage_above_expectation") * w).sum() / w.sum()).alias("cpoe"),
            pl.col("week").max().alias("last_week"),
        ).sort("team_abbr", "att", descending=[False, True])
    )
    qb_table = _table(["QB", "Team", "Att", "Time to throw", "Intended air yards", "CPOE", "Last week logged"], [
        [r["player_display_name"], r["team_abbr"], str(r["att"]), _num(r["ttt"], ".2f"), _num(r["iay"], ".1f"),
         _num(r["cpoe"], "+.1f"), str(r["last_week"])] for r in qb.to_dicts()
    ])

    games = season.finished.filter(pl.col("home_team").is_in([away, home]) | pl.col("away_team").is_in([away, home]))
    ok, checks = _checks(season, games["game_id"].to_list())
    met = games.filter(pl.col("home_team").is_in([away, home]) & pl.col("away_team").is_in([away, home])).to_dicts()
    met_text = "\n".join(f"- Week {g['week']}: {g['away_team']} {g['away_score']}, {g['home_team']} {g['home_score']}"
                         for g in met) or "- None so far"
    recent = games.sort("gameday").tail(6).to_dicts()
    return ok, "\n\n".join([
        _head(f"Data Brief: {away} at {home}, {season.season}", season, ["nflverse", "ftn", "ngs"], script),
        "Not in this data, so look it up before using it: injuries, starting quarterback, weather, playoff stakes.",
        overview, f"### Earlier meetings this season\n\n{met_text}",
        pair(away, home), pair(home, away),
        "\\* From FTN charting, which can lag games by 48 hours.",
        "## Quarterbacks (Next Gen Stats)\n\nAttempt-weighted averages of the weeks NGS published. "
        "Low-volume weeks are missing at the source, so attempts can be below the official total.\n\n" + qb_table,
        checks, _human(recent), NEXT,
    ]) + "\n"


def game(season: Season, game_id: str, script: str = "all") -> tuple[bool, str]:
    """One finished game: box score next to efficiency."""
    match = season.finished.filter(pl.col("game_id") == game_id).to_dicts()
    if not match:
        raise SystemExit(f"{game_id!r} is not a finished game in {season.season}. Format: 2026_16_AWAY_HOME")
    g = match[0]
    pbp = season.pbp.filter(pl.col("game_id") == game_id)
    eff = {r["team"]: r for r in metrics.team_efficiency(pbp, script).to_dicts()}
    box = {r["team"]: r for r in season.team_stats.filter(pl.col("game_id") == game_id).to_dicts()}
    a, h = g["away_team"], g["home_team"]

    def rows(src, spec):
        return [[label, *(_num(src[t][c], f) for t in (a, h))] for label, c, f in spec]

    box_rows = rows(box, [
        ("Passing yards (gross)", "passing_yards", "d"), ("Rushing yards", "rushing_yards", "d"),
        ("Interceptions thrown", "passing_interceptions", "d"), ("Fumbles lost", "fumbles_lost_total", "d"),
        ("Sacks taken", "sacks_suffered", "d"), ("Penalties", "penalties", "d"), ("Penalty yards", "penalty_yards", "d"),
    ])
    eff_rows = rows(eff, [
        ("Plays", "off_plays", "d"), ("EPA/play", "off_epa", "+.3f"), ("Success rate", "off_success", "pct"),
        ("Pass EPA", "off_pass_epa", "+.3f"), ("Rush EPA", "off_rush_epa", "+.3f"),
        ("Early-down EPA", "off_early_epa", "+.3f"), ("Late-down EPA", "off_late_epa", "+.3f"),
    ])
    swings = (
        pbp.filter(pl.col("epa").is_not_null() & pl.col("posteam").is_not_null() & pl.col("desc").is_not_null())
        .sort(pl.col("epa").abs(), descending=True).head(6)
    )
    swing_rows = [[f"Q{int(r['qtr'])} {r['time'] or ''}".strip(), r["posteam"], _num(r["epa"], "+.1f"),
                   r["desc"].replace("|", "/")[:150]] for r in swings.to_dicts()]
    ok, checks = _checks(season, [game_id])
    return ok, "\n\n".join([
        _head(f"Data Brief: {a} {g['away_score']}, {h} {g['home_score']} (Week {g['week']}, {season.season})", season, ["nflverse"], script),
        "## What the box score says", _table(["", a, h], box_rows),
        "## What the plays say", _table(["", a, h], eff_rows),
        "## Biggest swings by EPA\n\nEPA is from the listed team's side.",
        _table(["Clock", "Team with ball", "EPA", "Play"], swing_rows),
        checks, _human([g]), NEXT,
    ]) + "\n"
