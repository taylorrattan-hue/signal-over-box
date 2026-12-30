"""Editorial Paper & Ink. Values come from BRAND_BIBLE.md section 2.

Every chart goes out through `save`, which writes the PNG and a CSV of the same
rows, and refuses to run without a data credit or an exact X-safe size.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import polars as pl  # noqa: E402
from matplotlib import font_manager  # noqa: E402

from . import POLICY, ROOT  # noqa: E402
from .data import SOURCES  # noqa: E402

PAPER, CREAM, GRID = "#FAF8F5", "#EDE9E0", "#D6D1C4"
NAVY, SLATE = "#132A3E", "#4A5D6E"  # the only two text colors
AMBER, CRIMSON, TEAL = "#D97706", "#DC2626", "#0F766E"  # marks only

BRAND, HANDLE = POLICY["brand"], POLICY["handle"]
SANS, MONO = "Inter", "JetBrains Mono"
DPI = 135
SIZES = {"wide": (1600, 900), "square": (1080, 1080), "tall": (1080, 1350)}


def apply() -> None:
    for f in sorted((ROOT / "assets" / "fonts").glob("*.[ot]tf")):
        font_manager.fontManager.addfont(str(f))
    plt.rcParams.update({
        "font.family": [SANS, "DejaVu Sans"],
        "figure.facecolor": PAPER, "axes.facecolor": PAPER, "savefig.facecolor": PAPER,
        "text.color": NAVY, "axes.labelcolor": SLATE,
        "xtick.color": SLATE, "ytick.color": NAVY,
        "axes.edgecolor": GRID, "grid.color": GRID, "grid.linewidth": 0.8,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.axisbelow": True,
    })


def figure(size: str):
    """A blank figure at one of the three X-safe sizes."""
    apply()
    w, h = SIZES[size]
    return plt.figure(figsize=(w / DPI, h / DPI), dpi=DPI)


def footer(sources: list[str]) -> str:
    """Brand, X handle and data credit. Raises if a chart is about to ship without one."""
    if not sources:
        raise ValueError("Every chart needs at least one source.")
    unknown = [s for s in sources if s not in SOURCES]
    if unknown:
        raise ValueError(f"Unknown source {unknown}. Add it to references/policy.json and the data-legal rule first.")
    return f"{BRAND} | {HANDLE} | Data: " + "; ".join(SOURCES[s] for s in sources)


def draw_footer(fig, credit: str):
    """Draw the credit, wrapping between sources so none of it runs off the chart."""
    text = fig.text(0.05, 0.018, "", fontsize=10, color=SLATE, va="bottom", linespacing=1.3)
    renderer, limit = fig.canvas.get_renderer(), fig.get_size_inches()[0] * DPI * 0.95
    first, *rest = credit.split("; ")
    lines = [first]
    for part in rest:
        text.set_text(f"{lines[-1]}; {part}")
        if text.get_window_extent(renderer).x1 <= limit:
            lines[-1] += f"; {part}"
        else:
            lines[-1] += ";"
            lines.append(part)
    text.set_text("\n".join(lines))
    return text


def team_marks(ax, x, y, teams, *, logos: bool = False, sponsored: bool = False, **text) -> None:
    """Plot teams as abbreviations, or as logos on free editorial charts only."""
    if logos and sponsored:
        raise ValueError("Logos are not allowed on paid or sponsored work. Use abbreviations.")
    if logos:
        try:
            import sdvplot
        except ImportError as e:
            raise SystemExit("Logos need one more package: uv sync --extra logos") from e
        sdvplot.add_logos(ax, x, y, list(teams), league="nfl")
        return
    style = {"fontsize": 10, "weight": "bold", "color": NAVY, "ha": "center", "va": "center", **text}
    for xi, yi, t in zip(x, y, teams):
        ax.text(xi, yi, t, **style)


def headline(fig, title: str, subtitle: str) -> None:
    """Story headline, then scope, filter, cutoff and freshness."""
    # Fixed pixel offsets, so the spacing is the same at every chart size.
    h = fig.get_size_inches()[1] * DPI
    fig.text(0.05, 1 - 47 / h, title, fontsize=20, weight="bold", va="top")
    fig.text(0.05, 1 - 101 / h, subtitle, fontsize=11, color=SLATE, va="top", linespacing=1.4)
    fig._sob = {"Title": title, "Subtitle": subtitle}


def save(fig, path: Path, rows: pl.DataFrame, sources: list[str], final: bool = False) -> Path:
    """Write the CSV and the PNG. Without `final`, the PNG is stamped DRAFT."""
    text = getattr(fig, "_sob", None)
    if not text:
        raise ValueError("Call headline() first. Every chart needs a title and a scope line.")
    if rows.is_empty():
        raise ValueError("No rows to save next to the chart.")
    size = tuple(round(v * DPI) for v in fig.get_size_inches())
    if size not in SIZES.values():
        raise ValueError(f"{size[0]}x{size[1]} is not an approved size. Use figure('wide' | 'square' | 'tall').")

    credit = footer(sources)
    draw_footer(fig, credit)
    path.parent.mkdir(parents=True, exist_ok=True)
    rows.write_csv(path.with_suffix(".csv"))
    if not final:
        fig.text(0.5, 0.5, "DRAFT: NOT VERIFIED", fontsize=44, color=SLATE, alpha=0.16,
                 weight="bold", ha="center", va="center", rotation=30, zorder=10)
        path = path.with_name(f"{path.stem}-DRAFT{path.suffix}")
    # Stored inside the PNG so scripts/verify_output.py can check the file itself.
    meta = {**text, "Footer": credit, "Sources": ",".join(sources), "Final": str(final)}
    fig.savefig(path, dpi=DPI, metadata=meta)
    plt.close(fig)
    return path
