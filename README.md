# Signal Over Box

NFL analysis that looks for the places where the box score and the record mislead, then explains why in football terms.

This repo holds the code behind the charts and data briefs: loading, metric definitions, checks, and styling.

![Example chart: record vs. play-by-play efficiency](charts/2026-w16-record-vs-signal-DRAFT.png)

*Example output, stamped DRAFT because no one has done the box-score check.*

## What it does
- **Data briefs** for the league, a matchup, or a single game, with the scope and credit line built in
- **Garbage-time filters and sample cutoffs** with one written definition each
- **Checks** that compare final scores and yardage across tables, plus a checklist linking games to a published box score
- **Charts** that cannot be saved without a data credit, a CSV of the same rows, and an approved size
- **Guardrails** that stop AI tools from pulling data from sites that do not allow it

## Run it
Needs [uv](https://docs.astral.sh/uv/).
```
uv sync
uv run sob league
```
`SETUP.md` has the step-by-step version for Windows.

## How it works
- Definitions: [references/metrics.md](references/metrics.md), computed in [metrics.py](src/sob/metrics.py)
- Blocked sources, chart sizes, and credits: [references/policy.json](references/policy.json)
- Tests: `uv run pytest`

## Where AI fits
AI tools help with code, research briefs, and first drafts. Every argument starts with a human take, and a human edits, checks, and is accountable for every published piece.

## Data and licenses
- Code: MIT
- Data: [nflverse](https://github.com/nflverse) and its sources, under their owners' terms
- Anything using motion, play-action, blitz, or box counts: FTN Data via nflverse, CC-BY-SA 4.0
- Fonts: Inter and JetBrains Mono, SIL Open Font License

Not affiliated with the NFL or any team.
