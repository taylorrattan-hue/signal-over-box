"""Automated checks. They catch data errors. They do not replace the human check.

Everything here compares one nflverse table with another, so an error upstream
of nflverse would pass. That is why every brief also carries a checklist with
links to published box scores.
"""

from __future__ import annotations

import polars as pl

from .data import Season


def score_mismatches(finished: pl.DataFrame, pbp: pl.DataFrame) -> pl.DataFrame:
    """Finished games where play-by-play is missing or disagrees with the final score."""
    totals = pbp.group_by("game_id").agg(
        pl.col("total_home_score").max().alias("pbp_home"),
        pl.col("total_away_score").max().alias("pbp_away"),
    )
    return (
        finished.join(totals, on="game_id", how="left")
        .filter(
            pl.col("pbp_home").is_null()
            | (pl.col("pbp_home") != pl.col("home_score"))
            | (pl.col("pbp_away") != pl.col("away_score"))
        )
        .select("game_id", "away_score", "pbp_away", "home_score", "pbp_home")
        .sort("game_id")
    )


def yardage_mismatches(team_stats: pl.DataFrame, pbp: pl.DataFrame) -> pl.DataFrame:
    """Team-games where summed play-by-play yards differ from the team stat line."""
    sums = (
        pbp.filter(pl.col("posteam").is_not_null())
        .group_by("game_id", pl.col("posteam").alias("team"))
        .agg(pl.col("passing_yards").sum().alias("pbp_pass"), pl.col("rushing_yards").sum().alias("pbp_rush"))
    )
    return (
        team_stats.join(sums, on=["game_id", "team"], how="left")
        .filter(
            pl.col("pbp_pass").is_null()
            | (pl.col("pbp_pass") != pl.col("passing_yards"))
            | (pl.col("pbp_rush") != pl.col("rushing_yards"))
        )
        .select("game_id", "team", "passing_yards", "pbp_pass", "rushing_yards", "pbp_rush")
        .sort("game_id", "team")
    )


def uncharted_games(finished: pl.DataFrame, ftn: pl.DataFrame) -> list[str]:
    """Finished games FTN has not charted yet (it can take 48 hours)."""
    done = set(ftn["nflverse_game_id"].unique()) if ftn.width else set()
    return sorted(set(finished["game_id"]) - done)


def report(season: Season, game_ids: list[str] | None = None) -> tuple[bool, list[str]]:
    """Return (passed, lines). A score mismatch fails. A yardage mismatch warns."""
    finished, pbp, stats, ftn = season.finished, season.pbp, season.team_stats, season.ftn
    if game_ids is not None:
        keep = pl.col("game_id").is_in(game_ids)
        finished, pbp, stats = finished.filter(keep), pbp.filter(keep), stats.filter(keep)

    scores, yards = score_mismatches(finished, pbp), yardage_mismatches(stats, pbp)
    lines = [
        f"{'PASS' if scores.is_empty() else 'FAIL'}: final scores match play-by-play "
        f"in {finished.height - scores.height} of {finished.height} games"
    ]
    lines += [f"  - {r['game_id']}: play-by-play is missing or disagrees" for r in scores.to_dicts()]
    lines.append(
        f"{'PASS' if yards.is_empty() else 'WARN'}: yardage matches team stat lines "
        f"in {stats.height - yards.height} of {stats.height} team-games"
    )
    lines += [
        f"  - {r['game_id']} {r['team']}: pass {r['passing_yards']} vs {r['pbp_pass']}, "
        f"rush {r['rushing_yards']} vs {r['pbp_rush']} (stat line vs play-by-play)"
        for r in yards.to_dicts()
    ]
    if ftn.width:
        gaps = uncharted_games(finished, ftn)
        lines.append(
            f"{'WARN' if gaps else 'PASS'}: FTN charting present for {finished.height - len(gaps)} of {finished.height} games"
            + (f" (missing {', '.join(gaps)})" if gaps else "")
        )
    return scores.is_empty(), lines
