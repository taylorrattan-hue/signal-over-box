"""Metric definitions. Each one is written down once, here."""

from __future__ import annotations

import numpy as np
import polars as pl

ONE_SCORE = 8

# Garbage-time filters. Win probability is from the offense's side, so each range is symmetric.
SCRIPTS = {
    "all": "all eligible plays, no garbage-time filter",
    "clean": "Standard Clean (win probability 5-95%)",
    "neutral": "Neutral Script (win probability 20-80%, Q1-Q3)",
}


def eligible(pbp: pl.DataFrame, script: str = "all") -> pl.DataFrame:
    """Pass and run plays with a finite EPA.

    Drops kneels, spikes, two-point tries and plays nullified by penalty
    (nflverse labels those `no_play`). Scrambles are kept.
    """
    if script not in SCRIPTS:
        raise ValueError(f"Unknown script {script!r}. Use one of: {', '.join(SCRIPTS)}")
    plays = pbp.filter(
        pl.col("play_type").is_in(["pass", "run"])
        & pl.col("epa").is_not_null()
        & pl.col("epa").is_finite()
        & pl.col("posteam").is_not_null()
        & (pl.col("two_point_attempt").fill_null(0) == 0)
        & (pl.col("qb_kneel").fill_null(0) == 0)
        & (pl.col("qb_spike").fill_null(0) == 0)
    )
    if script == "clean":
        plays = plays.filter(pl.col("wp").is_between(0.05, 0.95))
    elif script == "neutral":
        plays = plays.filter(pl.col("wp").is_between(0.20, 0.80) & (pl.col("qtr") <= 3))
    return plays


def min_dropbacks(weeks: int) -> int:
    """15 dropbacks per week of season, capped at 240."""
    return min(15 * weeks, 240)


def qb_efficiency(pbp: pl.DataFrame, script: str = "all") -> tuple[pl.DataFrame, int]:
    """Quarterback table, plus the cutoff to print in the subtitle.

    Uses `qb_epa`, which does not charge the quarterback for a receiver's fumble
    after the catch. Label it "QB EPA", never plain "EPA".
    """
    cutoff = min_dropbacks(pbp["week"].n_unique())
    df = (
        eligible(pbp, script)
        .filter((pl.col("qb_dropback") == 1) & pl.col("passer_id").is_not_null() & pl.col("qb_epa").is_not_null())
        .group_by("passer_id")
        .agg(
            pl.col("passer").last(),
            pl.col("posteam").last().alias("team"),
            pl.len().alias("dropbacks"),
            pl.col("qb_epa").mean(),
            (pl.col("qb_epa") > 0).mean().alias("success"),
            pl.col("cpoe").mean(),
        )
        .filter(pl.col("dropbacks") >= cutoff)
        .sort("qb_epa", descending=True)
    )
    return df, cutoff


def _side(plays: pl.DataFrame, team_col: str, prefix: str) -> pl.DataFrame:
    is_pass, is_rush = pl.col("pass") == 1, pl.col("rush") == 1
    early = pl.col("down") <= 2
    epa, ok = pl.col("epa"), (pl.col("epa") > 0)
    out = plays.group_by(pl.col(team_col).alias("team")).agg(
        pl.len().alias("plays"),
        epa.mean().alias("epa"),
        epa.filter(is_pass).mean().alias("pass_epa"),
        epa.filter(is_rush).mean().alias("rush_epa"),
        epa.filter(early).mean().alias("early_epa"),
        epa.filter(~early).mean().alias("late_epa"),
        ok.mean().alias("success"),
        is_pass.filter(early).mean().alias("early_pass_rate"),
    )
    return out.rename({c: f"{prefix}_{c}" for c in out.columns if c != "team"})


def team_efficiency(pbp: pl.DataFrame, script: str = "all") -> pl.DataFrame:
    """EPA per play and success rate, offense (`off_`) and defense (`def_`)."""
    plays = eligible(pbp, script)
    return (
        _side(plays, "posteam", "off")
        .join(_side(plays, "defteam", "def"), on="team", how="inner")
        .with_columns((pl.col("off_epa") - pl.col("def_epa")).alias("net_epa"))
        .sort("team")
    )


def quadrants(pbp: pl.DataFrame) -> pl.DataFrame:
    """Offense and defense EPA per play, and which side of league average each is on.

    League average is the plain mean of the teams. `moves` is True when a team
    lands in a different quadrant under the Standard Clean filter.
    """
    good_off = pl.col("off_epa") > pl.col("off_epa").mean()
    good_def = pl.col("def_epa") < pl.col("def_epa").mean()

    def one(script: str) -> pl.DataFrame:
        return team_efficiency(pbp, script).select(
            "team", "off_epa", "def_epa",
            pl.when(good_off & good_def).then(pl.lit("both"))
            .when(good_off).then(pl.lit("offense"))
            .when(good_def).then(pl.lit("defense"))
            .otherwise(pl.lit("neither")).alias("quadrant"),
        )

    return (
        one("all").join(one("clean"), on="team", suffix="_clean")
        .with_columns((pl.col("quadrant") != pl.col("quadrant_clean")).alias("moves"))
        .sort("team")
    )


def records(finished: pl.DataFrame) -> pl.DataFrame:
    """Wins, losses, ties, point differential and record in one-score games."""
    home = finished.select(
        pl.col("home_team").alias("team"), (pl.col("home_score") - pl.col("away_score")).alias("margin")
    )
    away = finished.select(
        pl.col("away_team").alias("team"), (pl.col("away_score") - pl.col("home_score")).alias("margin")
    )
    m, close = pl.col("margin"), pl.col("margin").abs() <= ONE_SCORE
    return (
        pl.concat([home, away])
        .group_by("team")
        .agg(
            pl.len().alias("games"),
            (m > 0).sum().alias("w"),
            (m < 0).sum().alias("l"),
            (m == 0).sum().alias("t"),
            m.sum().alias("point_diff"),
            ((m > 0) & close).sum().alias("close_w"),
            ((m < 0) & close).sum().alias("close_l"),
            ((m == 0) & close).sum().alias("close_t"),
        )
        .with_columns(((pl.col("w") + 0.5 * pl.col("t")) / pl.col("games")).alias("win_pct"))
        .sort("team")
    )


def turnover_margin(team_stats: pl.DataFrame) -> pl.DataFrame:
    """Takeaways minus giveaways, all phases."""
    give = team_stats.select(
        "game_id", "team", "opponent_team",
        (pl.col("passing_interceptions") + pl.col("fumbles_lost_total")).alias("give"),
    )
    take = give.select("game_id", pl.col("team").alias("opponent_team"), pl.col("give").alias("take"))
    return (
        give.join(take, on=["game_id", "opponent_team"])
        .group_by("team")
        .agg((pl.col("take") - pl.col("give")).sum().alias("to_margin"))
    )


def special_teams(pbp: pl.DataFrame) -> pl.DataFrame:
    """Total EPA on kickoffs, punts, field goals and extra points, both sides of the ball.

    A season total, not a rate. Never filtered for garbage time. Plays nullified
    by penalty are left out, as they are for offense and defense.
    `st_epa` is the sum of `st_return`, `st_coverage` (kickoffs and punts, by
    which side the team was on) and `st_placekick` (field goals and extra points).
    """
    kicks = pbp.filter(
        pl.col("play_type").is_in(["kickoff", "punt", "field_goal", "extra_point"])
        & pl.col("epa").is_not_null() & pl.col("epa").is_finite() & pl.col("posteam").is_not_null()
    )
    kind = pl.col("play_type")
    # nflverse lists the receiving team as posteam on kickoffs, and the punting team on punts.
    sides = [
        kicks.select(pl.col(side).alias("team"), pl.col("epa") * sign,
                     pl.when(kind.is_in(["field_goal", "extra_point"])).then(pl.lit("placekick"))
                     .when(kind == returns).then(pl.lit("return")).otherwise(pl.lit("coverage")).alias("part"))
        for side, sign, returns in (("posteam", 1, "kickoff"), ("defteam", -1, "punt"))
    ]
    epa = pl.col("epa")
    return pl.concat(sides).group_by("team").agg(
        epa.sum().alias("st_epa"),
        *(epa.filter(pl.col("part") == p).sum().alias(f"st_{p}") for p in ("return", "coverage", "placekick")),
    ).sort("team")


def fit_line(x: pl.Series, y: pl.Series) -> tuple[float, float, float]:
    """Least-squares slope, intercept and r-squared."""
    df = pl.DataFrame({"x": x, "y": y})
    slope = df.select(pl.cov("x", "y") / pl.var("x")).item()
    intercept = y.mean() - slope * x.mean()
    r2 = df.select(pl.corr("x", "y")).item() ** 2
    return slope, intercept, r2


def gap_with_special_teams(df: pl.DataFrame) -> pl.Series:
    """The gap again, with special teams EPA per game as a second input to the fit.

    Needs net_epa, st_epa, games, win_pct and wins. Describes the season so far.
    A second input always fits at least as well, so a smaller gap is not proof of cause.
    """
    x = np.column_stack([np.ones(df.height), df["net_epa"].to_numpy(), (df["st_epa"] / df["games"]).to_numpy()])
    coef, *_ = np.linalg.lstsq(x, df["win_pct"].to_numpy(), rcond=None)
    expected = np.clip(x @ coef, 0, 1) * df["games"].to_numpy()
    return pl.Series("gap_st", df["wins"].to_numpy() - expected)


def record_vs_signal(
    finished: pl.DataFrame, pbp: pl.DataFrame, team_stats: pl.DataFrame, script: str = "all"
) -> tuple[pl.DataFrame, float]:
    """Compare each record with the one its play-by-play efficiency lines up with.

    Regresses win percentage on net EPA per play across the league this season.
    `gap` is actual wins minus the wins on that line. Describes the season so
    far. It is not a forecast.
    """
    df = (
        records(finished)
        .join(team_efficiency(pbp, script), on="team")
        .join(turnover_margin(team_stats), on="team", how="left")
        .join(special_teams(pbp), on="team", how="left")
        .with_columns(pl.col("st_epa").rank("min", descending=True).alias("st_rank"))
    )
    slope, intercept, r2 = fit_line(df["net_epa"], df["win_pct"])
    df = df.with_columns(
        (pl.col("w") + 0.5 * pl.col("t")).alias("wins"),
        ((intercept + slope * pl.col("net_epa")).clip(0, 1) * pl.col("games")).alias("signal_wins"),
    ).with_columns((pl.col("wins") - pl.col("signal_wins")).alias("gap"))
    df = df.with_columns(gap_with_special_teams(df))
    return df.sort("gap", descending=True), r2


def charting_profile(ftn: pl.DataFrame, pbp: pl.DataFrame, script: str = "all") -> pl.DataFrame:
    """Scheme rates from FTN charting. FTN credit is required wherever this is shown."""
    keyed = eligible(pbp, script).with_columns(pl.col("play_id").cast(pl.Int64))
    plays = keyed.join(
        ftn.with_columns(pl.col("nflverse_play_id").cast(pl.Int64)), left_on=["game_id", "play_id"], right_on=["nflverse_game_id", "nflverse_play_id"],
        how="inner", suffix="_ftn",
    )
    drop = pl.col("pass") == 1
    blitz = pl.col("n_blitzers") > 0
    offense = plays.group_by(pl.col("posteam").alias("team")).agg(
        pl.col("is_motion").mean().alias("off_motion_rate"),
        pl.col("is_play_action").filter(drop).mean().alias("off_pa_rate"),
        pl.col("epa").filter(drop & pl.col("is_play_action")).mean().alias("off_pa_epa"),
        pl.col("epa").filter(drop & blitz).mean().alias("off_epa_vs_blitz"),
    )
    defense = plays.group_by(pl.col("defteam").alias("team")).agg(
        blitz.filter(drop).mean().alias("def_blitz_rate"),
        pl.col("epa").filter(drop & blitz).mean().alias("def_epa_blitzing"),
        (pl.col("n_defense_box") >= 8).filter(pl.col("rush") == 1).mean().alias("def_stacked_box_rate"),
    )
    return offense.join(defense, on="team")
