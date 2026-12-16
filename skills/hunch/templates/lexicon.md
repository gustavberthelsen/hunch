# Visual Lexicon: what you say → what you mean

Claude reads this before visual work and writes to it after every translation (Hunch: reference card, compare page or a multiple-choice question).
Edit rows with the Hunch skill's `lexicon.py` (find / add / bump / contradict / edit / retire), not by hand-editing counts.

- **Count**: times the meaning was confirmed (a pick on a compare page, a "yes, that's it", a kept term on a reference card).
- **Conf**: HIGH (confirmed ×3+ or explicit), MED (confirmed once), LOW (inferred, not yet confirmed: ask before relying on it).
- **Context**: `3d` (3D/generative visuals), `web` (pages, layout, type), `dash` (dashboards, charts), `any`.
- **Why**: the reason, in your words. A reason Claude suggested starts with "inferred:" until you confirm it. With the reason, a meaning carries over to work it was never recorded on.
- **Not**: readings you rejected (variants you didn't pick, near misses you avoided). They stop the same wrong guess coming back.
- Rows are **reusable** meanings: they hold for any piece of work in that context. Details of one piece go into that project's brief, not here.
- A phrase can have **several rows** with different contexts. Use the row whose context matches the task.
- At count ≥ 3 and HIGH, `/hunch-review` offers to move the underlying preference into `taste-profile.md`.

## Phrases

| # | You say | Means (technical terms) | Why | Not (rejected readings) | Context | Evidence | Count | Conf | Last |
|---|---|---|---|---|---|---|---|---|---|

## Words that worked (prompt term → what it produced)

Terms that, when Claude used them in a build prompt, moved the result toward what you wanted.

| # | Term | Effect | Context | Evidence |
|---|---|---|---|---|

## Ambiguous phrases (resolve with a compare page before relying on them)

| Phrase | Competing meanings | Seen |
|---|---|---|

## Magnitude words (what "a bit", "slightly", "much" meant: where they landed)

| Word | Means | Context | Evidence | Count | Last |
|---|---|---|---|---|---|

## Exemplars (approved outputs to point at: "build it like this one")

| # | Path | What about it | Context | Date |
|---|---|---|---|---|

## Feedback rounds (per visual task. Misread = Claude got the meaning wrong: should go down. Polish = refining: fine)

| Date | Task | Misread | Polish | Context |
|---|---|---|---|---|

## Retired (rows taken out of Phrases: one-off, wrong or merged. Numbers are never reused)

| # | You say | Means (technical terms) | Context | Note | Retired |
|---|---|---|---|---|---|
