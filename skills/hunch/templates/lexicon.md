# Visual Lexicon: what you say → what you mean

Claude reads this before visual work and writes to it after every translation (Hunch: reference card, compare page or a multiple-choice question).
Edit rows with the Hunch skill's `lexicon.py` (find / add / bump / contradict), not by hand-editing counts.

- **Count**: times the meaning was confirmed (a pick on a compare page, a "yes, that's it", a kept term on a reference card).
- **Conf**: HIGH (confirmed ×3+ or explicit), MED (confirmed once), LOW (inferred, not yet confirmed: ask before relying on it).
- **Context**: `3d` (3D/generative visuals), `web` (pages, layout, type), `dash` (dashboards, charts), `any`.
- A phrase can have **several rows** with different contexts. Use the row whose context matches the task.
- At count ≥ 3 and HIGH, `/hunch-review` offers to move the underlying preference into `taste-profile.md`.

## Phrases

| # | You say | Means (technical terms) | Context | Evidence | Count | Conf | Last |
|---|---|---|---|---|---|---|---|

## Words that worked (prompt term → what it produced)

Terms that, when Claude used them in a build prompt, moved the result toward what you wanted.

| # | Term | Effect | Context | Evidence |
|---|---|---|---|---|

## Ambiguous phrases (resolve with a compare page before relying on them)

| Phrase | Competing meanings | Seen |
|---|---|---|

## Feedback rounds (per visual task; should go down over time)

| Date | Task | Rounds | Context |
|---|---|---|---|
