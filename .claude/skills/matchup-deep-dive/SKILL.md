---
name: matchup-deep-dive
description: Produce Thursday's Matchup Deep Dive for Signal Over Box, a two-team preview built unit against unit. Use for "Deep Dive", the Thursday post, a game preview, or a playoff matchup.
---
# Matchup Deep Dive

**Tuesday**
1. Run `uv run sob matchup AWAY HOME` and read the brief.
2. Look up what the data cannot know: injuries, expected starting quarterbacks, weather, playoff stakes, staff changes. Link each one. If the starter is not the quarterback who built the season numbers, say so first, because the team profile may not apply.
3. Ask `football-pro` for the staff history on both sides and the mechanism behind the biggest rank gaps.
4. Find the **pressure point**: where a strength meets a weakness, or where both units lean the same way.
5. Follow `.claude/rules/voice-editorial.md` steps 1 and 2, then end the turn.

**Wednesday:** outline and first draft from the user's take. The user edits.

**Thursday morning**
6. Rerun the brief. List every number that moved since Tuesday.
7. Run `fact-verifier` on the draft. Any BLOCK item stops publication.
8. Give the user the box-score links they still need to open.

Do not predict a score or give betting advice.
