---
name: chart-day
description: Produce Monday's Chart Day for Signal Over Box, a league-wide chart plus its brief. Use for "Chart Day", the Monday post, or any single-chart post.
---
# Chart Day

1. Run `uv run sob league`. If the user wants a different chart, build it in `charts.py` on `chart_theme.figure` and `chart_theme.save`.
2. Open the PNG and look at it. Check for overlapping labels, clipped text, and a missing credit.
3. Rerun with `--script clean`. If the teams at either end change, say so.
4. Report the automated checks, then what separates the teams at each end: one-score record, turnover margin, or schedule.
5. Follow `.claude/rules/voice-editorial.md` steps 1 and 2, then end the turn.
6. After the reply, offer three chart titles built from the user's own words. They pick or edit one.
7. Run `fact-verifier` on the post text.
8. When the user says they checked the box scores, run `uv run sob league --title "<their title>" --final`. Add `--hero TEAM` if one team is the story. Claude Code will ask them to confirm.

On a Monday that night's game has not been played, and corrections are still coming. Keep the "through" date visible.
