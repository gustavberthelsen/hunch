---
name: hunch-review
description: Periodic review of the user's Hunch Visual Lexicon. Promotes phrases confirmed three or more times into the taste profile (with per-item approval and a confirmed reason), resolves contradicted meanings, tidies one-off rows out of the lexicon, and shows the feedback-rounds trend for visual tasks (misreads, the number that should go down, separate from polish). Use when the user says "/hunch-review", "review my lexicon", "update my taste profile", "what have you learned about my taste", or "how many rounds am I taking". Good to run weekly.
allowed-tools: Read, Edit, Bash, AskUserQuestion
---

# Hunch review: from single picks to stable taste

The `hunch` skill writes one lexicon row per translation. This review turns rows that keep being confirmed into **stable** taste-profile lines, so Claude can use them as defaults without asking. It also keeps the lexicon clean, so lookups stay sharp. Run it weekly, or whenever the user asks.

Tool: `python3 "${CLAUDE_SKILL_DIR}/../hunch/scripts/lexicon.py"` (shortened to `lexicon.py` below). The data folder is `lexicon.py where`; `taste-profile.md` is in it. If the lexicon predates the Why / Not columns, run `lexicon.py migrate` first (it adds columns and tables and loses nothing).

## Steps

1. **Candidates:** `lexicon.py promote`. It lists
   - rows at count ≥ 3 and HIGH that `taste-profile.md` doesn't cite yet as `lexicon #N`,
   - which of those still **need a confirmed why**, and
   - rows marked CONTRADICTED.
2. **Get the missing whys first.** For each candidate without a confirmed why (empty, or starting `inferred:`), ask one question: offer your best reason as the first option, marked "(inferred)", plus 1–2 alternatives. Record the answer with `lexicon.py bump N --why "<their words>"`. A row they can't give a reason for stays in the lexicon and is not promoted. Why: a profile line without its reason gets applied blindly, including where it doesn't fit.
3. **Propose promotions** in one table: lexicon row → proposed taste-profile line (section, Keep/Avoid, preference, **why**, context, `stable`, evidence `lexicon #N`). Write the preference as a value where the row has one ("highlights below ~85% lightness"), not only an adjective. Also check `observed` lines already in the profile: if a lexicon row confirms one, propose changing it to `stable`.
   Ask for approval per item (AskUserQuestion with multiSelect, or "all / none / numbers"). Write only the approved lines, with Edit, into the matching section's table. Never overwrite an existing line silently: if new evidence contradicts it, show both and ask.
4. **Contradictions:** show each CONTRADICTED row with its note and ask which meaning holds now. If the old meaning still holds: `lexicon.py bump N --evidence "review <date>"`. If the new meaning holds: `lexicon.py add` (same phrase, new meaning, narrower context if that explains the difference, the old meaning as `--not`) and leave the old row LOW.
5. **Tidy one-off rows.** Go through `lexicon.py list` and test each row: *would this phrase mean the same on a different piece of work in this context?* Propose, in one table with per-row approval:
   - **Generalise**: the row holds a reusable meaning wrapped in project detail → `lexicon.py edit N --says … --means …` with the class-level wording (proposed new text in the table).
   - **Move to the project brief**: the row only makes sense for one piece ("the hole in the top of the cone") → append its text to that project's brief file, then `lexicon.py retire N --note "one-off: moved to <brief path>"`.
   - **Merge**: two rows say the same thing → bump the one that stays, retire the other with `--note "merged into #M"`.
   Never delete: `retire` keeps the row under "Retired", and its number is never reused.
6. **Ambiguous phrases:** if a phrase in "Ambiguous phrases" has since been resolved in one context (a confirmed row exists), say so in one line. Leave the table as a record.
7. **Rounds trend:** `lexicon.py rounds` prints, per week, the average *misread* rounds (Claude got the meaning wrong) and the average rounds in all. Show the numbers next to each other without grading them. Only misreads are meant to go down: polish rounds are healthy refining. Add one line on which phrase or dimension caused most misreads, if the rows show it.
8. **Close** with a 4-line summary: promoted N · whys confirmed N · rows tidied N (generalised / moved / merged) · average misreads this week vs. the last ones. Then add 1–3 "Words you earned" this period (terms from new rows, with plain meanings).

## Rules
- Per-item approval for every taste-profile change and every tidy action. Confirmed-meaning bookkeeping (bump, migrate) needs no approval.
- Keep taste-profile lines short (one preference each), with the why, and always cite the evidence.
- Don't invent preferences from a single row below count 3, except for an explicit "always / never" from the user, which the `hunch` skill records as `observed`.
- Never write an unconfirmed reason into the taste profile, not even marked `inferred`.
