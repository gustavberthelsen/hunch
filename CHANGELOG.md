# Changelog

## Unreleased

- **Launch page redesigned** with its own look, so it no longer shares Sticky's template: a light, ruled editorial layout, an interactive "vague word → readings" demo in the hero, tabbed page views and graphite orbs. The page no longer bundles Hazeglow and contains no third-party code.
- **Launch page covers 0.2:** a Flip view tab, pins, why and what you don't mean in the lexicon, Origin on the reference card, vibe-only cards, and misreads counted apart from polish. Screenshots refreshed (the reference example now starts with an Origin dimension).

## 0.2.0

The lexicon remembers *why*, and Claude stops counting polish as failure.
- **Why and Not on every meaning.** Lexicon rows gain a Why column (your reason; a reason Claude suggests is marked `inferred:` until you confirm it) and a Not column (readings you rejected). Taste-profile lines carry their why too, and `/hunch-review` only promotes a meaning once its reason is confirmed.
- **Reusable rows only.** Before writing, Claude checks whether a phrase would mean the same on other work. One-off details go into the project's brief instead. New `lexicon.py edit` and `retire` (rows move to a Retired table; numbers are never reused), and `/hunch-review` proposes tidying rows per item.
- **Polish nudges.** "A bit smaller" is applied directly, without a page or a question, and the amount it settled on is stored in a new Magnitude words table (`lexicon.py calibrate`). Tuned slider values are kept in the meaning, so preferences carry numbers, not only adjectives.
- **Rounds split into misread and polish** (`lexicon.py rounds --misread N --polish N`). Only misreads should go down.
- **Exemplars:** approved results you can point at (`lexicon.py exemplar`). Step 0 offers the closest one.
- **Compare page:** a Flip view (one variant at a time, full width, keys 1–6 and ← →, kept in the URL), Pin to keep exact slider states and restore them, and a copyable values line.
- **Generator pages:** a `seed` control adds a *New variation* button (key N), for 3D and generative work that two compare rounds haven't settled. Every pin and the final choice store the full config.
- **Reference card:** an Origin / process dimension first (risograph, string art, Swiss style…: new vocabulary section), an optional *why* on every Keep, and cards without an image for when you only have a vibe.
- `SKILL.md` keeps routing and memory rules; the page steps moved to `MODE_A.md` and `MODE_B.md`, read only when a page is built.
- `lexicon.py migrate` brings a 0.1 lexicon up to date without losing anything (writing commands do it automatically).

## 0.1.1

- **Install on machines that block plugin marketplaces:** `scripts/install_personal.py` installs the skills and commands as personal skills on macOS, Windows and Linux (`--dry-run`, `--uninstall`, never overwrites what it didn't create). The README and launch page now show both ways side by side.
- In a personal-skill install the commands are `/hunch-deconstruct` and `/hunch-compare`, so they can't collide with other `/compare` commands.

## 0.1.0

First public release.
- `hunch` skill with three modes: reference card (Keep / Don't care / Avoid, point at what you can't name), compare page (labelled variants with vocabulary sliders) and a single multiple-choice question.
- Visual Lexicon in a local data folder (`~/.hunch/` or `$HUNCH_DIR`): phrases → meanings with counts and confidence, words that worked, ambiguous phrases, feedback rounds. Starter glossary with 18 live demos.
- `hunch-review` skill: promotes meanings confirmed three times into the taste profile, with per-item approval, and shows the feedback-rounds trend.
- `/hunch:deconstruct` and `/hunch:compare` commands.
- Pages open and save in the Sticky VS Code extension (0.3.0+), with clipboard and download fallbacks.
