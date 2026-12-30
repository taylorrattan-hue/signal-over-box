# Canonical metrics

Code: `src/sob/metrics.py`. If this page and the code disagree, fix one of them before publishing.

| Term | Definition |
| --- | --- |
| **Eligible play** | `play_type` is pass or run with a finite EPA. Excludes kneels, spikes, two-point tries, and plays nullified by penalty. Scrambles count. |
| **EPA/play** | Mean `epa` over eligible plays. Defense is EPA allowed, so lower is better. |
| **Net EPA/play** | Offense EPA/play minus defense EPA/play allowed |
| **Success rate** | Share of eligible plays with EPA above zero |
| **Pass / rush** | Dropbacks (including sacks and scrambles) / designed runs |
| **Early downs** | First and second down |
| **QB dropback** | `qb_dropback == 1` with a valid passer ID |
| **QB EPA** | Mean `qb_epa` over dropbacks. Differs from EPA, mainly by not charging the quarterback for a receiver's fumble. Always label it "QB EPA". |
| **One-score game** | Final margin of 8 or fewer |
| **Turnover margin** | Takeaways minus giveaways, all phases |
| **Quadrant** | Offense EPA/play and defense EPA/play allowed, each against the plain mean of the 32 teams. A ringed team lands in a different quadrant under Standard Clean. |
| **ST EPA** | Season total EPA on kickoffs, punts, field goals and extra points, for the team minus against it. Excludes plays nullified by penalty. Never filtered for garbage time. Not part of net EPA/play. The CSV splits it into `st_return` and `st_coverage` (kickoffs and punts) and `st_placekick` (field goals and extra points). |
| **Signal wins / gap** | Win percentage regressed on net EPA/play across the 32 teams, times games. Gap is actual wins minus that. Describes the season so far. Never call it a projection. |
| **Gap with ST** | The same gap when special teams EPA per game is a second input beside net EPA/play. Descriptive only: a second input always fits at least as well, so a smaller gap does not prove cause. |

## Garbage-time filters
| Name | Flag | Keeps |
| --- | --- | --- |
| None | `--script all` (default) | All eligible plays |
| Standard Clean | `--script clean` | Win probability 5 to 95% |
| Neutral Script | `--script neutral` | Win probability 20 to 80%, quarters 1 to 3 |

## Cutoffs
- Quarterbacks: 15 dropbacks per week of season, capped at 240.
- Any split under 100 plays is labeled as thin.

## Every subtitle prints
Scope, filter, cutoff if there is one, latest week, and latest game date.

## Known quirks
- 2026 Week 8, Patriots at Dolphins: play-by-play sums to 130 Patriots rushing yards. The team stat line and ESPN both say 131. Use 131.
