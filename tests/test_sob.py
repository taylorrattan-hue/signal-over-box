"""Offline tests on small hand-made tables. No network needed."""

import polars as pl
import pytest

from sob import chart_theme as theme
from sob import charts, data, metrics, verify, voice


def plays(**over):
    base = {
        "game_id": ["g"] * 6, "week": [1] * 6,
        "posteam": ["A", "A", "B", "B", "A", "A"], "defteam": ["B", "B", "A", "A", "B", "B"],
        "play_type": ["pass", "run", "pass", "run", "pass", "no_play"],
        "pass": [1, 0, 1, 0, 1, 1], "rush": [0, 1, 0, 1, 0, 0], "down": [1, 2, 3, 1, None, 1],
        "qtr": [1, 2, 3, 4, 4, 1], "wp": [0.5, 0.97, 0.15, 0.5, 0.5, 0.5],
        "epa": [1.0, -0.5, 0.2, -0.2, 9.0, 7.0], "two_point_attempt": [0, 0, 0, 0, 1, 0],
        "qb_kneel": [0] * 6, "qb_spike": [0] * 6, "qb_dropback": [1, 0, 1, 0, 1, 1],
        "qb_epa": [1.5, -0.5, 0.2, -0.2, 9.0, 7.0], "cpoe": [1.0, None, 2.0, None, None, None],
        "passer_id": ["qa", None, "qb", None, "qa", "qa"], "passer": ["QA", None, "QB", None, "QA", "QA"],
        "total_home_score": [0, 0, 3, 3, 7, 7], "total_away_score": [0] * 6,
        "passing_yards": [10, None, 5, None, None, None], "rushing_yards": [None, 4, None, 2, None, None],
    }
    df = pl.DataFrame({**base, **over})
    # nflverse ships these as floats, so the tests do too.
    return df.with_columns(pl.col(pl.Int64).cast(pl.Float64))


SCHED = pl.DataFrame({
    "game_id": ["g", "h", "i"], "home_team": ["A", "B", "A"], "away_team": ["B", "A", "B"],
    "home_score": [7, 20, 10], "away_score": [0, 20, 30],
})


def test_two_point_tries_and_nullified_plays_do_not_count():
    eff = {r["team"]: r for r in metrics.team_efficiency(plays()).to_dicts()}
    assert eff["A"]["off_plays"] == 2
    assert eff["A"]["off_epa"] == pytest.approx(0.25)
    assert eff["B"]["def_epa"] == pytest.approx(0.25)
    assert eff["A"]["net_epa"] == pytest.approx(0.25)


def test_infinite_or_missing_epa_is_dropped():
    df = plays(epa=[float("inf"), -0.5, float("nan"), None, 9.0, 7.0])
    assert metrics.eligible(df)["epa"].to_list() == [-0.5]


def test_garbage_time_filters():
    assert metrics.eligible(plays()).height == 4
    assert metrics.eligible(plays(), "clean").height == 3  # drops the 97% play
    assert metrics.eligible(plays(), "neutral").height == 1  # also drops 15% and the fourth quarter
    with pytest.raises(ValueError):
        metrics.eligible(plays(), "vibes")


def test_dropback_cutoff_scales_then_caps():
    assert [metrics.min_dropbacks(w) for w in (1, 10, 16, 18)] == [15, 150, 240, 240]


def test_qb_table_uses_qb_epa_and_the_cutoff():
    many = pl.concat([plays()] * 15)
    df, cutoff = metrics.qb_efficiency(many)
    assert cutoff == 15
    assert dict(zip(df["passer"], df["qb_epa"])) == pytest.approx({"QA": 1.5, "QB": 0.2})
    assert metrics.qb_efficiency(plays())[0].is_empty()


def season(scores, weeks=(1, 1, 1)):
    sched = SCHED.with_columns(home_score=pl.Series(scores, dtype=pl.Int64), week=pl.Series(weeks))
    pbp = pl.DataFrame({"week": [1.0], "game_date": ["2026-09-13"]})
    return data.Season(2026, pbp, sched, pl.DataFrame())


def test_scope_line_names_unplayed_games():
    base = "through Week 1 (2026-09-13)"
    assert season([7, 20, 10]).freshness == base
    assert season([7, 20, None]).freshness == f"{base}, B-A not included"
    assert season([None, None, None]).freshness == f"{base}, 3 games not included"
    # A later week that has not started is not "missing".
    assert season([7, 20, None], weeks=(1, 1, 2)).freshness == base


def test_quadrants_flip_defense_and_flag_teams_the_filter_moves():
    # With garbage time A looks good; the 99% play is the only reason.
    df = plays(epa=[-1.0, 5.0, 0.2, 0.2, 9.0, 7.0], wp=[0.5, 0.99, 0.5, 0.5, 0.5, 0.5])
    q = {r["team"]: r for r in metrics.quadrants(df).to_dicts()}
    assert (q["A"]["quadrant"], q["B"]["quadrant"]) == ("both", "neither")
    assert (q["A"]["quadrant_clean"], q["B"]["quadrant_clean"]) == ("neither", "both")
    assert q["A"]["moves"] and q["B"]["moves"]


def test_spread_separates_labels_and_leaves_clear_ones_alone():
    out = charts.spread([(0, 0), (5, 3), (500, 500)], [(46, 24)] * 3)
    (x0, y0), (x1, y1), far = out
    assert abs(x0 - x1) >= 45.9 or abs(y0 - y1) >= 23.9
    assert far == (500, 500)


def test_records_handle_ties_and_one_score_games():
    r = {x["team"]: x for x in metrics.records(SCHED).to_dicts()}["A"]
    assert (r["w"], r["l"], r["t"]) == (1, 1, 1)
    assert (r["close_w"], r["close_l"], r["close_t"]) == (1, 0, 1)
    assert r["win_pct"] == pytest.approx(0.5)
    assert r["point_diff"] == -13


def test_turnover_margin_is_zero_sum():
    ts = pl.DataFrame({"game_id": ["g", "g"], "team": ["A", "B"], "opponent_team": ["B", "A"],
                       "passing_interceptions": [2, 0], "fumbles_lost_total": [1, 1]})
    assert dict(metrics.turnover_margin(ts).iter_rows()) == {"A": -2, "B": 2}


def test_special_teams_counts_kicks_only_and_is_zero_sum():
    df = plays(play_type=["kickoff", "punt", "field_goal", "extra_point", "pass", "no_play"],
               epa=[1.0, -0.5, 2.0, 0.1, 9.0, 7.0])
    st = {r["team"]: r for r in metrics.special_teams(df).to_dicts()}
    assert {t: r["st_epa"] for t, r in st.items()} == pytest.approx({"A": 0.5 - 2.1, "B": 2.1 - 0.5})
    # A receives the kickoff (+1.0) and covers its own punt (-0.5). B kicks both placekicks.
    assert [st["A"][f"st_{p}"] for p in ("return", "coverage", "placekick")] == pytest.approx([1.0, -0.5, -2.1])
    assert [st["B"][f"st_{p}"] for p in ("return", "coverage", "placekick")] == pytest.approx([0.5, -1.0, 2.1])


def test_gap_with_special_teams_uses_both_inputs():
    df = pl.DataFrame({"net_epa": [0.1, -0.1, 0.0, 0.05], "st_epa": [10.0, 5.0, -10.0, -4.0], "games": [10, 10, 10, 8]})
    df = df.with_columns((0.5 + 2 * pl.col("net_epa") + 0.1 * pl.col("st_epa") / pl.col("games")).alias("win_pct"))
    df = df.with_columns((pl.col("win_pct") * pl.col("games")).alias("wins"))
    assert metrics.gap_with_special_teams(df).to_list() == pytest.approx([0] * 4, abs=1e-9)


def test_fit_line():
    assert metrics.fit_line(pl.Series([0.0, 1, 2]), pl.Series([1.0, 3, 5])) == pytest.approx((2, 1, 1))


def test_score_check_catches_wrong_and_missing_games():
    good = SCHED.head(1)
    assert verify.score_mismatches(good, plays()).is_empty()
    assert verify.score_mismatches(good.with_columns(home_score=pl.lit(10)), plays()).height == 1
    assert verify.score_mismatches(SCHED, plays()).height == 2


def test_yardage_check_catches_one_yard():
    stats = pl.DataFrame({"game_id": ["g", "g"], "team": ["A", "B"], "passing_yards": [10, 5], "rushing_yards": [4, 3]})
    assert verify.yardage_mismatches(stats, plays())["team"].to_list() == ["B"]


def test_draft_history_refuses_pro_football_reference_years():
    with pytest.raises(ValueError):
        data.draft_history(2007)


def test_footer_needs_a_known_source():
    with pytest.raises(ValueError):
        theme.footer([])
    with pytest.raises(ValueError):
        theme.footer(["mystery"])
    assert theme.footer(["nflverse"]) == "Signal Over Box | @Signalocerball | Data: nflverse"
    assert theme.footer(["ftn"]) == "Signal Over Box | @Signalocerball | Data: FTN Data via nflverse (CC-BY-SA 4.0)"


@pytest.mark.parametrize("size", list(theme.SIZES))
def test_long_credits_wrap_and_stay_whole(size):
    fig = theme.figure(size)
    for sources in (["nflverse"], ["nflverse", "ftn", "ngs"], ["nflverse", "ftn", "ngs", "otc"]):
        credit = theme.footer(sources)
        text = theme.draw_footer(fig, credit)
        assert text.get_window_extent(fig.canvas.get_renderer()).x1 <= theme.SIZES[size][0] * 0.95
        assert text.get_text().replace("\n", " ") == credit


def test_logos_are_off_by_default_and_banned_on_sponsored_work():
    ax = theme.figure("square").add_subplot()
    theme.team_marks(ax, [0.5], [0.5], ["KC"])
    assert [t.get_text() for t in ax.texts] == ["KC"] and not ax.images
    theme.team_marks(ax, [0.5], [0.5], ["KC"], sponsored=True)
    with pytest.raises(ValueError):
        theme.team_marks(ax, [0.5], [0.5], ["KC"], logos=True, sponsored=True)


@pytest.mark.parametrize("line", [
    "Let's delve into it", "This is a testament to coaching", "It’s not just the scheme—it's the cap",
    "Bottom Line: they lost", "They wanted it more", "a crowded landscape",
])
def test_lint_flags(line):
    assert voice.lint(line)


@pytest.mark.parametrize("line", [
    "Kansas City blitzed on 41% of dropbacks.", "He did not justify the cost.", "The run game was efficient on early downs.",
])
def test_lint_leaves_plain_football_alone(line):
    assert not voice.lint(line)
