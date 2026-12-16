# Changelog

## 0.1.0

First public release.
- `hunch` skill with three modes: reference card (Keep / Don't care / Avoid, point at what you can't name), compare page (labelled variants with vocabulary sliders) and a single multiple-choice question.
- Visual Lexicon in a local data folder (`~/.hunch/` or `$HUNCH_DIR`): phrases → meanings with counts and confidence, words that worked, ambiguous phrases, feedback rounds. Starter glossary with 18 live demos.
- `hunch-review` skill: promotes meanings confirmed three times into the taste profile, with per-item approval, and shows the feedback-rounds trend.
- `/hunch:deconstruct` and `/hunch:compare` commands.
- Pages open and save in the Sticky VS Code extension (0.3.0+), with clipboard and download fallbacks.
