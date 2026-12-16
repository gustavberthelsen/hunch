<p align="center"><img src="docs/icon.png" width="96" alt=""></p>

# Hunch

**You know it when you see it, but can't say it. Hunch lets Claude Code show you options, find the right design word for the one you pick, and remember what your words mean next time.**

A Claude Code plugin with three ways in:

- **Reference card** (`/hunch:deconstruct <image>`): Claude breaks an image you like into named qualities (*tight tracking*, *backdrop blur*, *low-key palette*…), starting with the process or tradition that makes the look (*risograph*, *string art*, *Swiss style*), each with a plain-language line and a few deliberate *near misses*. You mark each one **Keep / Don't care / Avoid** (and can say why you keep it), or drag a box around "this bit" when you can't name it. Claude names it for you. No image, only a vibe? Claude works out the visual language behind it and puts the rules on a card the same way, before anything is built.
- **Compare page** (`/hunch:compare`, or offered when your feedback is vague): 2–4 labelled variants of what Claude built, each testing one meaning of your words ("flat" → *elevation*, *tonal contrast*, *glass layering*), with sliders named after the vocabulary. See them side by side, or **flip** through them one at a time at full size (best for UI, where spacing only reads at real size). **Pin** a slider state to come back to it. For 3D or generative work that two rounds haven't settled, the same page becomes a **generator**: a *New variation* button, knobs named after your kept terms, pins for the good ones.
- **One multiple-choice question** in chat, when words are enough to separate the readings.

Everything you pick lands in your **Visual Lexicon**, a plain Markdown file of *what you say → what you mean*, with **why** (in your words) and what you **don't** mean (the readings you turned down). It also learns what your size words mean ("a bit" = about 12%) and keeps a shelf of results you approved, so Claude can start from them. A meaning confirmed three times is used without asking. `/hunch-review` turns repeated picks into a taste profile (each line with its reason), moves one-off notes out of the lexicon, and tracks how often Claude misread you, which is the number that should go down. Polish rounds don't count against it: refining is normal.

Not affiliated with Anthropic.

## Install

1. **Sticky** (VS Code extension, 0.3.0 or later), which shows the pages and saves your picks: download `sticky-<version>.vsix` from [Sticky's latest release](https://github.com/gustavberthelsen/sticky/releases/latest), then in VS Code: Command Palette → **Extensions: Install from VSIX…**. Without it, pages still work but hand results over by clipboard.
2. **Hunch**, in one of two ways. Pick **one**:

   **A. As a plugin**, in Claude Code:
   ```
   /plugin marketplace add gustavberthelsen/hunch
   /plugin install hunch@hunch
   ```

   **B. As personal skills**, if `/plugin marketplace add` says it is *blocked by enterprise policy* (your organisation only allows approved marketplaces). Same skills, no marketplace. In a terminal:
   ```
   git clone https://github.com/gustavberthelsen/hunch
   python3 hunch/scripts/install_personal.py
   ```
   On Windows, use `py -3` instead of `python3`. Restart Claude Code afterwards. The commands are then `/hunch-deconstruct` and `/hunch-compare` (instead of `/hunch:deconstruct` and `/hunch:compare`; everything below works with either spelling). To update: `git pull` and run the script again. Remove it with `--uninstall`; `--dry-run` shows what it would do. The script never overwrites a skill or command it didn't create, unless you pass `--force`. Check your organisation's rules for personal skills first.

Needs Python 3. Optional extras:
- Screenshot check of compare pages: `npm install -g playwright-core && npx playwright install chromium-headless-shell` (Google Chrome or Edge also works as the browser).
- Zooming into parts of a reference on Windows/Linux: `python3 -m pip install pillow` (macOS uses the built-in `sips`).

## Use

| You have… | Say | What happens |
|---|---|---|
| A reference image you like but can't describe | `/hunch:deconstruct poster.png` (`/hunch-deconstruct` in a personal-skill install) | A reference card opens in a Sticky tab. Mark Keep / Don't care / Avoid, point at anything you can't name, press **Save brief**, say "done" |
| Vague feedback on something Claude built | just say it ("looks flat", "not quite right", "more premium"), or `/hunch:compare` (`/hunch-compare`) | One quick question, or a compare page: pick the closest (keys 1–4, ← →, or Flip for full size), fine-tune with the sliders, Pin what's worth keeping, press **Use this** |
| A word on the tip of your tongue | open `glossary.html` in your data folder | A visual dictionary: every word with a live demo and a less↔more slider, searchable by feeling ("glow", "busy", "flat") |
| Small tweaks ("a bit smaller", "slightly warmer") | just say it | No page, no question: Claude applies it and remembers how big "a bit" was for you |
| A week of picks | `/hunch-review` | Repeated meanings become stable taste-profile lines with their reasons (you approve each one), contradictions get resolved, one-off rows are tidied away, and the misread trend is shown |

Before any visual work, Claude checks your lexicon first, and says back how it reads your words: *"Reading 'flat' as missing elevation, like last time. Not touching the colours."*

Try it without your own files: the [examples/](examples/) folder has a compare page and a reference card ready to open in Sticky.

### Make your other skills use it (optional)
Add a line like this to your `CLAUDE.md`, so Claude checks the lexicon even when Hunch isn't triggered:
```
Before visual or design work, run the hunch skill's Step 0: look up my words in the Visual Lexicon, read the matching taste-profile sections, and check the exemplars.
```

## Your data

Your lexicon lives in one folder, created on first use: **`~/.hunch/`**, or wherever `HUNCH_DIR` points. To use your own folder (for example one you sync or keep in git), set it in Claude Code's settings:
```json
{ "env": { "HUNCH_DIR": "/path/to/your/Visual Lexicon" } }
```

| File | What it is | Who writes it |
|---|---|---|
| `lexicon.md` | What you say → what you mean (why, what you don't mean, count, confidence, evidence), words that worked in prompts, ambiguous phrases, magnitude words, exemplars, feedback rounds (misread vs polish), retired rows | Claude, after every translation |
| `taste-profile.md` | Your stable likes and dislikes by dimension (form, light, typography…), each with its reason | `/hunch-review`, with your approval |
| `glossary.html` | Visual dictionary with live demos. Starts with 18 terms; Claude adds the words you pick | Claude |
| `crops/` | Example crops from your references, used by the glossary | Claude |

All plain text you can read and edit. Updating from 0.1? Your lexicon gets the new columns and tables the first time Claude writes to it (or run `lexicon.py migrate`); nothing in it is lost. Results of each page are saved next to it in `.review/<page>/choice.json` or `brief.json` (add `.review/` to `.gitignore` if you like).

## How it works

- Claude writes a small JSON config and `make_page.py` turns it into a self-contained page from a fixed template (dark-first, with a light toggle). Pages are written next to the image or source they're about.
- A compare page loads your page several times in frames and sets different values in each, through a tiny `window.__tweak` hook (CSS custom properties) or a settings object on `window`. See [examples/plan-card.html](examples/plan-card.html).
- Claude opens pages in **Sticky** with a link (`vscode://gustavberthelsen.sticky/open?b64=…`). Sticky's local server saves the result (`POST /__review/sidecar`) and Claude reads it back. If a page isn't connected, the result goes to the Claude chat input, the clipboard, or a copy-and-download dialog instead, so nothing is lost.

## Privacy

Everything stays on your machine. Pages are served by Sticky on `127.0.0.1` with a per-session token. Your lexicon is local files. No telemetry, and no network calls beyond what Claude Code itself makes.

## Limits

- Saving needs Sticky in VS Code. In other editors, pages still work but hand results over by clipboard.
- Sticky opens files inside a folder open in VS Code only, so Claude builds pages inside your project.
- Compare pages need a page whose look can be driven by parameters (CSS variables or a settings object), or separate files per variant.
- The vocabulary and glossary are in English. Your own words can be in any language and are stored as you wrote them.
- Most hands-on testing has been on macOS. Windows and Linux are covered by automated tests. Issues are welcome.

## Where the idea comes from

- The problem has a name: the **gulf of envisioning**, the gap between knowing what you want and turning it into a prompt. Subramonyam, Pea, Pondoc, Agrawala & Seifert, *Bridging the Gulf of Envisioning: Cognitive Challenges in Prompt Based Interactions with LLMs*, CHI '24. [doi:10.1145/3613904.3642754](https://doi.org/10.1145/3613904.3642754)
- **Show dimensions instead of asking for words.** DesignWeaver surfaces design dimensions from generated images into a palette; novices wrote longer prompts with more domain vocabulary. Tao, Liang, Peng, Wang, Palani & Dow, *DesignWeaver: Dimensional Scaffolding for Text-to-Image Product Design*, CHI '25. [doi:10.1145/3706598.3714211](https://doi.org/10.1145/3706598.3714211)
- **Name the dimensions first, then make variants along them.** Suh, Chen, Min, Li & Xia, *Luminate: Structured Generation and Exploration of Design Space with Large Language Models for Human-AI Co-Creation*, CHI '24. [doi:10.1145/3613904.3642400](https://doi.org/10.1145/3613904.3642400)
- **Learn from corrections without retraining.** PRELUDE/CIPHER infers a user's preferences from their edits as short text and retrieves them by context. Gao, Taymanov, Salinas, Mineiro & Misra, *Aligning LLM Agents by Learning Latent Preference from User Edits*, NeurIPS 2024. [arXiv:2404.15269](https://arxiv.org/abs/2404.15269)
- **Odd one out:** the compare page's "which one doesn't belong, and why?" comes from George Kelly's repertory grid (*The Psychology of Personal Constructs*, 1955).

## Development
```
skills/hunch/          the skill: SKILL.md (routing, memory), MODE_A.md / MODE_B.md (page steps), VOCABULARY.md, scripts/, templates/
skills/hunch-review/   the periodic review skill
commands/              /hunch:deconstruct, /hunch:compare
scripts/               install_personal.py (personal-skill install), build_site.js
examples/              plan-card (compare) and poster (reference card), with configs and built pages
test/                  python -m unittest discover test · node --test test/pages.e2e.test.js · scenarios.md (routing checks)
docs/                  launch page: docs/src/index.html → node scripts/build_site.js → docs/index.html
```
- `python3 -m unittest discover test` runs the script tests.
- `node --test test/pages.e2e.test.js` drives the example pages in a browser through Sticky's server. It needs a Sticky checkout (`STICKY_DIR`, or `../sticky`) and Playwright (`PLAYWRIGHT_MODULE`), and skips itself without them.
- After changing `SKILL.md` or a mode file, walk through `test/scenarios.md` in a fresh session: a skill is only as good as what it makes Claude do.
- After changing a template or an example config, rebuild the examples: `python3 skills/hunch/scripts/make_page.py compare --config examples/plan-card.compare.json --out examples/plan-card.compare.html` (and `reference` for the poster). CI checks they are up to date.
- To try the plugin from a local checkout: `/plugin marketplace add ./path/to/hunch`.
- Releases: bump the version in `.claude-plugin/plugin.json`, update `CHANGELOG.md`, then push a `v<version>` tag.

## License
MIT.
