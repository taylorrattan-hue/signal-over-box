"""Loading. Everything that touches the network lives here.

Some nflverse tables are copied from Pro Football Reference and are blocked until
Sports Reference gives permission. The list is in references/policy.json.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import nflreadpy as nfl
import polars as pl

from . import POLICY

SOURCES: dict[str, str] = POLICY["credits"]
# nflverse fills draft fields from the NFL from 2008 on, and from Pro Football Reference before that.
FIRST_CLEAN_DRAFT = 2008


@dataclass
class Season:
    """One season of data, cut off at `through_week` when given."""

    season: int
    pbp: pl.DataFrame
    schedule: pl.DataFrame
    team_stats: pl.DataFrame
    ftn: pl.DataFrame = field(default_factory=pl.DataFrame)
    ngs_passing: pl.DataFrame = field(default_factory=pl.DataFrame)
    updated: str = "unknown"

    @property
    def finished(self) -> pl.DataFrame:
        return self.schedule.filter(pl.col("home_score").is_not_null())

    @property
    def max_week(self) -> int:
        return int(self.pbp["week"].max())

    @property
    def max_date(self) -> str:
        return str(self.pbp["game_date"].max())

    @property
    def pending(self) -> list[str]:
        """Games up to the latest week that have no final score yet, as AWAY-HOME."""
        late = self.schedule.filter((pl.col("week") <= self.max_week) & pl.col("home_score").is_null())
        return [f"{g['away_team']}-{g['home_team']}" for g in late.sort("game_id").to_dicts()]

    @property
    def freshness(self) -> str:
        text, missing = f"through Week {self.max_week} ({self.max_date})", self.pending
        if len(missing) > 2:
            return f"{text}, {len(missing)} games not included"
        return f"{text}, {' and '.join(missing)} not included" if missing else text


def load_season(season: int | None = None, through_week: int | None = None, charting: bool = False) -> Season:
    season = season or nfl.get_current_season()
    schedule = nfl.load_schedules(season)
    pbp = nfl.load_pbp(season)
    updated = (nfl.get_metadata(pbp) or {}).get("nflverse_timestamp", "unknown")
    team_stats = nfl.load_team_stats(season)
    ftn = nfl.load_ftn_charting(season) if charting else pl.DataFrame()
    ngs = nfl.load_nextgen_stats(season, "passing") if charting else pl.DataFrame()

    if through_week is not None:
        pbp = pbp.filter(pl.col("week") <= through_week)
        team_stats = team_stats.filter(pl.col("week") <= through_week)
        if charting:
            ftn = ftn.filter(pl.col("week") <= through_week)
            ngs = ngs.filter(pl.col("week").is_between(1, through_week))
        # Blank out later results so records match the cutoff.
        late = pl.col("week") > through_week
        schedule = schedule.with_columns(
            pl.when(late).then(None).otherwise(pl.col(c)).alias(c)
            for c in ("home_score", "away_score", "result")
        )
    return Season(season, pbp, schedule, team_stats, ftn, ngs, updated)


def draft_history(first: int = FIRST_CLEAN_DRAFT) -> pl.DataFrame:
    """Drafted players with year, round, pick and team, 2008 onward only."""
    if first < FIRST_CLEAN_DRAFT:
        raise ValueError(f"Draft data before {FIRST_CLEAN_DRAFT} comes from Pro Football Reference and is blocked.")
    return (
        nfl.load_players()
        .filter(pl.col("draft_year") >= first)
        .select("gsis_id", "display_name", "position", "college_name", "draft_year", "draft_round", "draft_pick", "draft_team")
        .sort("draft_year", "draft_pick")
    )


def boxscore_link(game: dict) -> str:
    """A page where a human can check numbers against a published box score."""
    if game.get("espn"):
        return f"[ESPN box score](https://www.espn.com/nfl/boxscore/_/gameId/{game['espn']})"
    return "no link available"
