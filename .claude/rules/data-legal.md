# Data and legal

A working policy, not legal advice. `references/policy.json` holds the lists, and the guard hook enforces them.

## Sources we use
| Source | Covers | Credit line |
| --- | --- | --- |
| nflverse | play-by-play, EPA, schedules, team stats | `Signal Over Box \| @Signalocerball \| Data: nflverse` |
| FTN | motion, play-action, blitz, box counts | `Data: FTN Data via nflverse (CC-BY-SA 4.0)` |
| Next Gen Stats | time to throw, air yards, CPOE | `Data: NFL Next Gen Stats via nflverse` |
| Over The Cap | contracts | `Data: Over The Cap via nflverse` |

- nflverse's code is MIT licensed. **The data still belongs to its owners**, so do not call it "open source" or "copyright free".
- FTN credit is a license term. Share-alike may extend to charts built on it, so publish those under CC-BY-SA 4.0.
- Quote individual Next Gen Stats and Over The Cap numbers with credit. Do not republish whole tables.
- Kaggle Big Data Bowl files: read that year's competition rules before any commercial use. Not every year allows it.

## Blocked
- **Sports Reference sites**, including Pro Football Reference and Stathead. Their terms bar using their content as AI prompts.
- **Four nflverse tables that carry Pro Football Reference data**: snap counts, combine, draft picks, and PFR advanced stats. Status: permission request to be sent by the user. Unblock only when the user shows a written yes.
- **Draft fields before 2008** in nflverse's player table, for the same reason. Later years come from the NFL. `sob.data.draft_history` enforces this.
- **PFF, Fantasy Points Data, SumerSports, NFL Pro**: no fetching and no republishing. The block also covers their job pages, so the user opens those.
- **`nfl_data_py`**: archived. Use `nflreadpy`.

For every web search, pass `blocked_domains` with the full list from `references/policy.json`.

## Trademarks and images
- Abbreviations are the default.
- Logos only on free editorial charts, only through `chart_theme.team_marks(logos=True)`, and only when the user asks.
- Never logos on anything paid, sponsored, or for sale, including ads, banners, thumbnails for sponsored video, and merch.
- No player headshots. No broadcast footage or stills.

## Timing
| Data | Ready |
| --- | --- |
| Play-by-play | Overnight after games. Corrections can land through Wednesday night. |
| FTN charting | Can lag a game by 48 hours, so Monday night is usually missing on Tuesday. |
| Next Gen Stats | Nightly in season |
| Participation | Once a year after the postseason. Never build a weekly chart on it. |

Thursday morning is the canonical rebuild. Anything published earlier shows its "through" date and may need an update.
