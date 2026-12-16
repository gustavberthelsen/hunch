---
name: hunch-review
description: Periodic review of the user's Hunch Visual Lexicon. Promotes phrases confirmed three or more times into the taste profile (with per-item approval), resolves contradicted meanings, tidies ambiguous phrases, and shows the feedback-rounds trend for visual tasks (the number that should go down). Use when the user says "/hunch-review", "review my lexicon", "update my taste profile", "what have you learned about my taste", or "how many rounds am I taking". Good to run weekly.
allowed-tools: Read, Edit, Bash, AskUserQuestion
---

# Hunch review: from single picks to stable taste

The `hunch` skill writes one lexicon row per translation. This review turns rows that keep being confirmed into **stable** taste-profile lines, so Claude can use them as defaults without asking. Run it weekly, or whenever the user asks.

Tool: `python3 "${CLAUDE_SKILL_DIR}/../hunch/scripts/lexicon.py"` (shortened to `lexicon.py` below). The data folder is `lexicon.py where`; `taste-profile.md` is in it.

## Steps

1. **Candidates:** `lexicon.py promote`. It lists
   - rows at count ≥ 3 and HIGH that `taste-profile.md` doesn't cite yet as `lexicon #N`, and
   - rows marked CONTRADICTED.
2. **Propose promotions** in one table: lexicon row → proposed taste-profile line (section, Keep/Avoid, preference in plain words, context, `stable`, evidence `lexicon #N`). Also check `observed` lines already in the profile: if a lexicon row confirms one, propose changing it to `stable`.
   Ask for approval per item (AskUserQuestion with multiSelect, or "all / none / numbers"). Write only the approved lines, with Edit, into the matching section's table. Never overwrite an existing line silently: if new evidence contradicts it, show both and ask.
3. **Contradictions:** show each CONTRADICTED row with its note and ask which meaning holds now. If the old meaning still holds: `lexicon.py bump N --evidence "review <date>"`. If the new meaning holds: `lexicon.py add` (same phrase, new meaning, narrower context if that explains the difference) and leave the old row LOW.
4. **Ambiguous phrases:** if a phrase in "Ambiguous phrases" has since been resolved in one context (a confirmed row exists), say so in one line. Leave the table as a record.
5. **Rounds trend:** `lexicon.py rounds` prints the average feedback rounds per visual task by week. Show the numbers next to each other without grading them, plus one line on which phrase or dimension caused most rounds, if the rows show it.
6. **Close** with a 3-line summary: promoted N · contradictions resolved N · average rounds this week vs. the last ones. Then add 1–3 "Words you earned" this period (terms from new rows, with plain meanings).

## Rules
- Per-item approval for every taste-profile change. The lexicon itself is Claude's record and needs no approval.
- Keep taste-profile lines short (one preference each) and always cite the evidence.
- Don't invent preferences from a single row below count 3, except for an explicit "always / never" from the user, which the `hunch` skill records as `observed`.
