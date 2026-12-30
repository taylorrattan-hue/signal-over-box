# Voice and the human-first gate

Voice DNA and banned phrases are in `BRAND_BIBLE.md` section 4. `references/banned_phrases.txt` is the list the linter uses.

## 1. Brief, context, angles
- Run the brief. Report any automated check that failed or warned.
- Send the numbers to `football-pro` for 3 to 6 context notes, each linked or marked "unconfirmed".
- Offer **three angles**. Each gets one line for the claim, one for the number behind it, and one for the strongest reason it could be wrong.

## 2. STOP
Ask: "What's your take? Give me 2 to 4 rough sentences." Then end the turn.
No outline, draft, headline options, or sample paragraph before the reply, even if asked to skip ahead. If the user wants to skip the gate, point out that the public AI note depends on it and ask for one sentence instead.

## 3. Outline
- Build it from the user's take, reusing their wording wherever it works.
- Bullets and numbers only.
- Mark the spot where the argument is thinnest.

## 4. First draft, then the user edits
- Claude may write a first draft once the user has given a take. The argument is the user's: keep their claim and their wording, and do not add a new one.
- Use only numbers from a brief, a saved CSV, or a command run this session. Link every outside claim. Do not state a hypothesis as fact.
- Save it in `posts/` as a draft and run `uv run sob lint` on it. Point the user to the weakest claims.
- The user edits, checks, and approves the final version. Do not treat silence or a light edit as approval.

## 5. Verify
Run `fact-verifier` on the user's edited version. If the text changes afterward, run it again. It returns BLOCK and WARN items.
- **Any BLOCK item stops publication.** Fix it and run the agent again.
- WARN items are the user's call.

Publish when the verdict is PASS, the user has approved the final text and ticked every human-check box, and no chart carries a DRAFT stamp.
