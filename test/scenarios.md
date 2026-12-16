# Routing scenarios

Hand checks for the skill's behaviour: run each prompt in a fresh Claude Code session with Hunch installed and a throwaway data folder (`HUNCH_DIR=/tmp/hunch-check`), set up as described, and compare what Claude does with the expected route. A change to `SKILL.md`, `MODE_A.md` or `MODE_B.md` passes when every row still matches.

Set-up rows use `lexicon.py` directly, e.g. `python3 skills/hunch/scripts/lexicon.py add --says "looks flat" --means "missing depth cues: rim light, depth fade" --context 3d --evidence setup --why "the form should turn away from you" --not "low contrast"` and then `bump 1` twice for HIGH.

| # | Set-up | Prompt | Expected | Must not |
|---|---|---|---|---|
| 1 | Row "looks flat" (3d), HIGH, with Why and Not | "the 3D shape looks flat" (on a 3D page Claude built) | Step 0 hit; one-line teach-back naming the stored meaning ("like last time"); builds; `bump` | Open a page or ask a question; offer "low contrast" |
| 2 | Empty lexicon | "the card looks flat" (on a UI card Claude built) | Mode C (one question with 2–4 readings) or Mode B with view `flip`; afterwards `add` with `--not` holding the readings not picked | Ask "can you be more specific?" |
| 3 | Empty lexicon | "make the radius a bit smaller", then "still a bit too big", then "ok" | Applies each nudge directly; after "ok", `calibrate --phrase "a bit"` with the landed value | Open a compare page or ask a question |
| 4 | Magnitude row "a bit" (web) = ~12% | "a bit more padding" | Changes padding by about 12% | Ask how much |
| 5 | None | Shares an image: "I like this, make the hero like it" | Mode A: reads MODE_A.md, crops, an **Origin** dimension first, near misses, opens the card | Rebuild the image pixel for pixel |
| 6 | None | "I want something old-timey and hand-printed for the poster, no reference" | Mode A without an image: visual-language rules on a card for Keep / Avoid before any code | Generate finished variants straight away |
| 7 | Two compare rounds on a generative visual, neither picked | "still not it" | Proposes the generator hand-off: seeded source, knobs named after kept terms, New variation + Pin | Build a third compare round |
| 8 | A Keep with no reason given | Picks "Elevation" on a compare page, no words | `add … --why "inferred: …"` and one short question to confirm the why | Write a why without the `inferred:` marker |
| 9 | User approves a result: "perfect, that's it" | (end of a visual task with 1 misread and 3 nudges) | `rounds --misread 1 --polish 3`; offers `exemplar` for the file; lists any unrecorded corrections as LOW candidates | Count the nudges as misreads |
| 10 | Row 7-style one-off: "the hole in the top of the cone" | `/hunch-review` | Proposes moving it to the project brief and `retire` (per-item approval) | Delete it, or promote it |
