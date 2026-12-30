---
name: data-brief
description: Build a verified Data Brief for an NFL team, game, or trend, with context notes and three angles. Use when the user asks what the numbers say, wants a story idea, or asks whether a result was real.
---
# Data Brief

1. Pick the command: `uv run sob game <game_id>` for a finished game, `uv run sob matchup AWAY HOME` for two teams, `uv run sob league` for the whole league. Read the file it writes in `briefs/`.
2. If none of them answers the question, write a short polars query on `sob.data` and `sob.metrics` and add the result to the closest brief under a new heading, with the sample size.
3. If the result could be garbage time, rerun with `--script clean` and report both.
4. Report the automated checks. If they failed, stop there.
5. Follow `.claude/rules/voice-editorial.md` steps 1 and 2: `football-pro` notes, three angles, ask for the take, end the turn.
