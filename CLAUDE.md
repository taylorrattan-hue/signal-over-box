# Signal Over Box

NFL analysis brand (X: `@Signalocerball`, Substack: `@Signaloverbox`) covering all 32 teams. The job: show where the box score and the record mislead, and explain why in football terms.

**Starting or resuming:** read `BRAND_BIBLE.md`. Section 5 has the locked decisions, current phase, and next step. When the user says "Resume from BRAND_BIBLE.md", confirm the phase in two sentences and pick up there. After each approved phase, update that section.

## Hard rules
1. **No draft before the user's take.** Brief, context notes, three angles, then stop and ask for the user's 2 to 4 sentence take. After that, Claude may write a first draft. The user edits, checks, and approves the final version. Full process: `.claude/rules/voice-editorial.md`.
2. **Every number comes from a brief, a saved CSV, or a command run this session.** Never from memory.
3. **`--final` belongs to the user.** Never tick a human-check box or pass `--final` until they say in chat that they checked the box scores.
4. **Look up anything current.** Staff, injuries, starters, contracts, and playoff stakes need a linked source from this session.
5. **Do not work around a blocked call.** Tell the user what was blocked and offer another source.
6. **Finish the interview for a phase before building it.** Build only after "Approved — build Phase X."

## Layout
| Path | What it is |
| --- | --- |
| `BRAND_BIBLE.md` | Identity, visuals, bios, voice, decisions, roadmap |
| `.claude/rules/` | Data and legal, voice, X compliance |
| `.claude/agents/` | `football-pro` (why it happened), `fact-verifier` (is it right) |
| `.claude/skills/` | `data-brief`, `chart-day`, `matchup-deep-dive` |
| `.claude/hooks/guard.py` | Blocks banned sites, tables, and packages |
| `references/metrics.md` | The canonical metric definitions |
| `references/rulebook_2026.md`, `gm_scouting_rubric.md` | Rules, cap, and scheme reference |
| `references/policy.json` | One list of blocked sources, chart sizes, credit lines |
| `src/sob/` | Python package. `data.py` loads, `metrics.py` defines, `chart_theme.py` draws |
| `scripts/verify_output.py` | Checks every chart: CSV, size, credit, stamp |
| `briefs/`, `charts/`, `posts/` | Output. `posts/` holds first drafts and the user's edited finals |

## Commands
```
uv sync                                 install or update
uv run sob verify                       check the season's data
uv run sob league --hero KC             Chart Day brief and chart
uv run sob quadrant                     32-team offense vs. defense chart
uv run sob matchup BAL CIN              matchup brief, away team first
uv run sob game 2026_16_SF_KC           one finished game
uv run sob lint posts/draft.md          flag banned phrases
uv run python scripts/verify_output.py  check all charts
uv run pytest                           after any code change
```
`--script clean` or `--script neutral` applies a garbage-time filter. `--season` and `--week` set the window. Team codes are nflverse's: the Rams are `LA`, Washington is `WAS`.

## Weekly rhythm (12 to 15 hours, no Sundays)
Mon: Chart Day. Tue: pick the matchup, first brief, user's take. Wed: Claude's first draft, user edits. Thu morning: rerun and verify. Thu afternoon: publish the Deep Dive. Fri: Substack Notes and portfolio. Sat: queue Sunday posts.
Never plan work for a Sunday. YouTube is on hold until after the Super Bowl.

## Code
Python with `uv`, polars, matplotlib. A new metric gets one definition in `metrics.py`, a test, and an entry in `references/metrics.md`. Downloads go through `data.py`. Charts go through `chart_theme.save`.
