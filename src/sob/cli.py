"""Command line: sob verify | league | quadrant | matchup | game | lint"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import ROOT


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="sob", description="Signal Over Box data briefs and charts")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def add(name: str, text: str, script: bool = True):
        p = sub.add_parser(name, help=text)
        p.add_argument("--season", type=int)
        p.add_argument("--week", type=int, help="ignore everything after this week")
        if script:
            p.add_argument("--script", choices=("all", "clean", "neutral"), default="all", help="garbage-time filter")
        return p

    add("verify", "check the season's data", script=False)
    p = add("league", "Chart Day: record vs. signal brief and chart")
    p.add_argument("--title", default="Record vs. play-by-play efficiency")
    p.add_argument("--hero", help="team to highlight, e.g. KC")
    p.add_argument("--final", action="store_true", help="drop the DRAFT stamp, only after the human check")
    p = add("quadrant", "32-team offense vs. defense EPA chart", script=False)
    p.add_argument("--title", default="Offense vs. defense, by EPA per play")
    p.add_argument("--hero", help="team to highlight, e.g. KC")
    p.add_argument("--final", action="store_true", help="drop the DRAFT stamp, only after the human check")
    p = add("matchup", "Matchup Deep Dive brief")
    p.add_argument("away")
    p.add_argument("home")
    add("game", "brief for one finished game").add_argument("game_id")
    sub.add_parser("lint", help="flag banned phrases in a draft").add_argument("file", type=Path)
    args = ap.parse_args(argv)

    if args.cmd == "lint":
        from . import voice
        hits = voice.lint(args.file.read_text(encoding="utf-8"))
        for n, phrase in hits:
            print(f"line {n}: {phrase}")
        print(f"{len(hits)} flagged" if hits else "Clean")
        return 1 if hits else 0

    from . import brief, charts, metrics, verify
    from .data import load_season

    s = load_season(args.season, args.week, charting=args.cmd in ("matchup", "verify"))
    if args.cmd == "verify":
        ok, lines = verify.report(s)
        print(f"Data {s.freshness}, updated {s.updated}")
        print("\n".join(lines))
        return 0 if ok else 1

    if args.cmd == "quadrant":
        ok, lines = verify.report(s)
        print("\n".join(lines))
        if args.final and not ok:
            print("Automated checks failed, so no final chart was written.", file=sys.stderr)
            return 1
        df = metrics.quadrants(s.pbp)
        sub_t = ("EPA per play on offense and allowed on defense. All 32 teams. Lines are league average.\n"
                 f"{s.season}, {s.freshness}. All eligible plays, no garbage-time filter.")
        name = f"{s.season}-w{s.max_week:02d}-quadrant"
        png = charts.quadrant(df, args.title, sub_t, ROOT / "charts" / f"{name}.png",
                              hero=args.hero.upper() if args.hero else None, final=args.final)
        print(f"Changes quadrant under Standard Clean: {', '.join(df.filter('moves')['team']) or 'none'}")
        print(f"Chart: charts/{png.name} and charts/{name}.csv")
        return 0 if ok else 1

    tag = "" if args.script == "all" else f"-{args.script}"
    if args.cmd == "league":
        ok, text = brief.league(s, args.script)
        name = f"{s.season}-w{s.max_week:02d}-record-vs-signal{tag}"
    elif args.cmd == "matchup":
        away, home = args.away.upper(), args.home.upper()
        ok, text = brief.matchup(s, away, home, args.script)
        name = f"{s.season}-after-w{s.max_week:02d}-{away}-at-{home}{tag}"
    else:
        ok, text = brief.game(s, args.game_id, args.script)
        name = f"{args.game_id}{tag}"

    out = ROOT / "briefs" / f"{name}.md"
    out.parent.mkdir(exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(f"Brief: briefs/{out.name}")

    if args.cmd == "league":
        if args.final and not ok:
            print("Automated checks failed, so no final chart was written.", file=sys.stderr)
            return 1
        df, _ = metrics.record_vs_signal(s.finished, s.pbp, s.team_stats, args.script)
        scope = metrics.SCRIPTS[args.script]
        scope = scope[0].upper() + scope[1:]
        sub_t = (f"Actual wins minus the wins each team's net EPA per play lines up with. All 32 teams.\n"
                 f"{s.season}, {s.freshness}. {scope}.")
        png = charts.record_gap(df, args.title, sub_t, ROOT / "charts" / f"{name}.png",
                                hero=args.hero.upper() if args.hero else None, final=args.final)
        print(f"Chart: charts/{png.name} and charts/{name}.csv")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
