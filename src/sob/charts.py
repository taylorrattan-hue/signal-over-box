"""Chart builders. The five core templates arrive in Phase 3."""

from __future__ import annotations

from pathlib import Path

import polars as pl

from . import chart_theme as theme


LABEL_BOX = (42, 18)  # pixels a team abbreviation needs
OUTLINED_BOX = (50, 22)  # the same with an outline around it
MAX_NUDGE = 10  # pixels a label may move before the quadrant prints a warning


def spread(points: list[tuple[float, float]], sizes: list[tuple[float, float]],
           rounds: int = 400) -> list[tuple[float, float]]:
    """Push overlapping label boxes apart. Everything is in pixels."""
    pos = [list(p) for p in points]
    for _ in range(rounds):
        clear = True
        for i in range(len(pos)):
            for j in range(i + 1, len(pos)):
                dx, dy = pos[j][0] - pos[i][0], pos[j][1] - pos[i][1]
                over_x = (sizes[i][0] + sizes[j][0]) / 2 - abs(dx)
                over_y = (sizes[i][1] + sizes[j][1]) / 2 - abs(dy)
                if over_x <= 0.01 or over_y <= 0.01:
                    continue
                clear = False
                axis, over, d = (0, over_x, dx) if over_x < over_y else (1, over_y, dy)
                step = over / 2 * (1 if d >= 0 else -1)
                pos[i][axis] -= step
                pos[j][axis] += step
        if clear:
            break
    return [tuple(p) for p in pos]


def quadrant(df: pl.DataFrame, title: str, subtitle: str, out: Path,
             hero: str | None = None, final: bool = False) -> Path:
    """Offense against defense EPA per play. Up and right is better on both sides."""
    d = df.to_dicts()
    fig = theme.figure("square")
    ax = fig.add_axes((0.105, 0.115, 0.85, 0.67))
    xs, ys = [r["off_epa"] for r in d], [r["def_epa"] for r in d]
    pad_x, pad_y = (max(xs) - min(xs)) * 0.09, (max(ys) - min(ys)) * 0.12
    # The y axis runs backwards because fewer EPA allowed is better.
    ax.set(xlim=(min(xs) - pad_x, max(xs) + pad_x), ylim=(max(ys) + pad_y, min(ys) - pad_y))
    ax.grid(True)
    ax.axvline(df["off_epa"].mean(), color=theme.NAVY, linewidth=1)
    ax.axhline(df["def_epa"].mean(), color=theme.NAVY, linewidth=1)
    ax.tick_params(length=0, labelsize=9, labelcolor=theme.SLATE)
    for axis in (ax.xaxis, ax.yaxis):
        axis.set_major_formatter(lambda v, _: "0" if abs(v) < 1e-9 else f"{v:+.2f}")
    for t in (*ax.get_xticklabels(), *ax.get_yticklabels()):
        t.set_family(theme.MONO)
    ax.set_xlabel("Offense EPA/play (right is better)", fontsize=10.5, labelpad=6)
    ax.set_ylabel("Defense EPA/play allowed (up is better)", fontsize=10.5, labelpad=6)
    for x, y, ha, va, label in ((0.99, 0.985, "right", "top", "Above average at both"),
                                (0.01, 0.985, "left", "top", "Defense carries"),
                                (0.99, 0.015, "right", "bottom", "Offense carries"),
                                (0.01, 0.015, "left", "bottom", "Below average at both")):
        ax.text(x, y, label, transform=ax.transAxes, ha=ha, va=va, fontsize=9.5, color=theme.SLATE)

    fig.canvas.draw()
    true = [tuple(p) for p in ax.transData.transform(list(zip(xs, ys)))]
    placed = spread(true, [OUTLINED_BOX if r["moves"] else LABEL_BOX for r in d])
    spots = ax.transData.inverted().transform(placed)
    nudges = {}
    for r, (lx, ly), a, b in zip(d, spots, true, placed):
        nudges[r["team"]] = max(abs(a[0] - b[0]), abs(a[1] - b[1]))
        is_hero = r["team"] == hero
        edge = theme.AMBER if is_hero else theme.SLATE if r["moves"] else "none"
        box = {"facecolor": theme.CREAM if is_hero else theme.PAPER, "edgecolor": edge,
               "linewidth": 2 if is_hero else 1.1, "boxstyle": "round,pad=0.12,rounding_size=0.45"}
        theme.team_marks(ax, [lx], [ly], [r["team"]], zorder=5, bbox=box)
        # Text again on top, so no neighbor's background can cut into it.
        theme.team_marks(ax, [lx], [ly], [r["team"]], zorder=6)

    if far := {t: round(n) for t, n in nudges.items() if n > MAX_NUDGE}:
        print(f"Labels moved more than {MAX_NUDGE} px from their value, look before using: {far}")
    theme.headline(fig, title, subtitle)
    fig.text(0.056, 0.812, "TEAM", fontsize=8.5, weight="bold",
             bbox={"facecolor": theme.PAPER, "edgecolor": theme.SLATE, "linewidth": 1.1,
                   "boxstyle": "round,pad=0.2,rounding_size=0.45"})
    fig.text(0.112, 0.811, "Changes quadrant when lopsided game situations are removed (win probability 5-95% only)",
             fontsize=9.5)
    return theme.save(fig, out, df, ["nflverse"], final)


def record_gap(df: pl.DataFrame, title: str, subtitle: str, out: Path,
               hero: str | None = None, final: bool = False) -> Path:
    """Ranked bars: wins above or below what play-by-play efficiency lines up with."""
    d = df.sort("gap").to_dicts()
    fig = theme.figure("tall")
    ax = fig.add_axes((0.17, 0.095, 0.78, 0.735))

    colors = [theme.CRIMSON if r["gap"] > 0 else theme.TEAL for r in d]
    ax.barh(range(len(d)), [r["gap"] for r in d], height=0.62, color=colors)
    ax.axvline(0, color=theme.NAVY, linewidth=1)
    limit = max(abs(r["gap"]) for r in d) * 1.25
    ax.set(xlim=(-limit, limit), ylim=(-0.7, len(d) - 0.3), yticks=[])
    ax.grid(axis="x")
    ax.spines["left"].set_visible(False)
    ax.tick_params(length=0)
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:+.0f}" if v else "0")
    ax.set_xlabel("Wins above or below the efficiency line", fontsize=10.5, labelpad=6)
    for t in ax.get_xticklabels():
        t.set_family(theme.MONO)

    trans = ax.get_yaxis_transform()
    for i, r in enumerate(d):
        is_hero = r["team"] == hero
        if is_hero:
            ax.axhspan(i - 0.5, i + 0.5, xmin=-0.16, color=theme.CREAM, zorder=0, clip_on=False)
        rec = f"{r['w']}-{r['l']}" + (f"-{r['t']}" if r["t"] else "")
        ax.text(-0.155, i, r["team"], transform=trans, fontsize=10, va="center", weight="bold")
        ax.text(-0.015, i, rec, transform=trans, fontsize=9, va="center", ha="right",
                family=theme.MONO, color=theme.SLATE)
        if i < 3 or i >= len(d) - 3 or is_hero:
            pad = limit * 0.015 * (1 if r["gap"] > 0 else -1)
            ax.text(r["gap"] + pad, i, f"{r['gap']:+.1f}", fontsize=9.5, va="center",
                    ha="left" if r["gap"] > 0 else "right", family=theme.MONO,
                    bbox={"facecolor": theme.CREAM if is_hero else theme.PAPER, "edgecolor": "none", "pad": 1})

    theme.headline(fig, title, subtitle)
    for x, color, label in ((0.05, theme.CRIMSON, "Record runs ahead of the play"),
                            (0.40, theme.TEAL, "Play runs ahead of the record")):
        fig.text(x, 0.845, "■", color=color, fontsize=11, family="DejaVu Sans")
        fig.text(x + 0.023, 0.845, label, fontsize=10.5)
    return theme.save(fig, out, df, ["nflverse"], final)
