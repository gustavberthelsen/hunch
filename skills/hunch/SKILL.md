---
name: hunch
description: Translator between the user's visual intuition and precise design vocabulary, with a memory that improves over time. Three modes. (A) Deconstruct a reference image into named qualities on a Reference Card where the user marks Keep / Don't care / Avoid and can point at parts they can't name. (B) Compare 2–4 labelled variants of Claude's own output side by side, with sliders named after the vocabulary, when feedback is vague. (C) One multiple-choice question in chat when a vague phrase has a few clear readings. Every result is written to the user's Visual Lexicon (what they say → what they mean) and taste profile, which are read before all visual work. Use when the user says "/hunch", "/hunch:deconstruct", "/hunch:compare", shares a reference image they like ("I like this", "make it like this", "this vibe"), gives vague visual feedback ("looks flat", "not quite right", "off", "too much", "it's missing something", "more premium"), says they can't describe what they want, or pastes a block starting "[reference brief" or "[compare result".
allowed-tools: Read, Edit, Write, Bash, Glob, Grep, AskUserQuestion
---

# Hunch: show, pick, name, remember

People often know what they want when they **see** it but lack the words to **say** it. Research calls this the *gulf of envisioning* (Subramonyam et al., CHI '24). So don't make the user describe. Make them **recognise**: show options, let them pick, point and slide. Then **you** supply the precise word, **say it back**, and **store** the mapping so you need to ask less next time.

Design sources: DesignWeaver (dimension palettes from images, CHI '25), Luminate (name the dimensions first, CHI '24), taste learning from pairwise picks, Kelly's repertory grid (odd one out), PRELUDE/CIPHER (learn preferences from user edits and retrieve them by context, NeurIPS '24).

## Files

- **Data folder** (the user's memory): `python3 "${CLAUDE_SKILL_DIR}/scripts/lexicon.py" where` prints it (`$HUNCH_DIR`, default `~/.hunch/`). Any lexicon command creates it on first use.
  - `lexicon.md`: their phrases → meanings (with counts and confidence), words that worked, ambiguous phrases, feedback rounds
  - `taste-profile.md`: stable Keep / Avoid preferences by dimension
  - `glossary.html`: a visual dictionary with live demos (they browse it; you add terms). `crops/` holds example crops for it.
- **Skill:** `${CLAUDE_SKILL_DIR}/`
  - `VOCABULARY.md`: term bank by dimension. Read the relevant section for Mode A/B.
  - `scripts/lexicon.py` (where / init / find / list / add / bump / contradict / word / ambiguous / rounds / promote)
  - `scripts/make_page.py` (compare | reference), `scripts/result.py` (read the saved pick or brief), `scripts/crop.py` (zoom into a region), `scripts/open_page.py` (open a page in Sticky), `scripts/shoot.mjs` (screenshot a page)
  - `templates/compare.html`, `templates/reference-card.html`: never edit per use. Write a JSON config and run make_page.py.
- **Sticky** (VS Code extension, 0.3.0+) shows the pages and saves results. Without it, pages still work but hand results over by clipboard.

Every script below lives in `${CLAUDE_SKILL_DIR}/scripts/`: run it as `python3 "${CLAUDE_SKILL_DIR}/scripts/<name>.py" …` (or `node "${CLAUDE_SKILL_DIR}/scripts/shoot.mjs" …`). The short names in the steps (`crop.py`, `result.py`, `lexicon.py`) mean exactly that. If `python3` isn't found (common on Windows), use `python` or `py -3`.

## Step 0: Always, before any visual work (silent)

1. `python3 "${CLAUDE_SKILL_DIR}/scripts/lexicon.py" find <their key words> --context <3d|web|dash|any>`. Key words = the words they actually used ("flat", "premium", "calm"), not filler like "this vibe". Use `any` for photos and anything that isn't 3D, web or a dashboard. If they gave no descriptive words, skip the lookup.
   - **HIGH/MED match:** use the stored meaning and name it in your teach-back ("Reading 'flat' as missing depth cues, like last time").
   - **LOW or ambiguous match:** don't rely on it. Go to Mode C or B.
2. Read the matching sections of `taste-profile.md` in the data folder. Treat `stable` lines as defaults and `observed` lines as leans.

## Choose the mode

| Situation | Do |
|---|---|
| Feedback is clear and specific | Just do it, after a one-line teach-back |
| A vague phrase with **2–4 clear readings** that words can separate | **Mode C**: one multiple-choice question |
| Vague feedback on something **visual you built**, where the readings only make sense when seen | **Mode B**: compare page |
| They share a **reference image** they like, or want something "like this" | **Mode A**: reference card |
| They want an **exact copy** of a mockup | Rebuild it faithfully instead (a mockup-to-HTML skill, if one is installed). Mode A is for taste, not pixels |

Don't open a page for something a single question settles. Don't ask a word question about something only the eye can settle.

## Mode A: Deconstruct a reference (`/hunch:deconstruct <image>`)

1. **Look properly.** Read the image and get its size (`crop.py --image X --size`). Estimate boxes as fractions (pixel position ÷ the image size from `--size`), then crop 3–6 telling areas with `crop.py --image X --box x,y,w,h --out <scratch folder>/crop-N.png` and Read the crops. Adjust a box if the crop shows it's off. Detail words (moiré, hatching, grain, tint) come from crops, not from the thumbnail. If crop.py exits with code 3 (no Pillow or sips), work from the whole image.
2. **Go through every dimension** in `VOCABULARY.md` that applies. Skip what a still image can't show (e.g. Motion). For a mixed image, such as a page mockup with a 3D hero, cover only the part they pointed at unless they say otherwise. Typical sets: **3D / generative**: Form, Rendering, Light & colour, Texture, Depth, Composition. **Web / UI**: Layout, Hierarchy, Typography, Surface, Colour system, Density, plus Light & colour, Texture or Composition where they show. **Photos** (interiors, products, fashion, places): Materials & finish, Light & colour, Form, Texture, Composition, Styling. **Dashboards**: Encoding, Ink & emphasis, Layout, Colour. A dimension or term outside the bank is fine when it's an established word people in that field use (e.g. *wood grain*, *patina*); see rule 5. For each, pick the **2–4 terms that actually describe this image**. Add 1–3 **near misses** (`"near_miss": true`): plausible words that do *not* fit, so they can rule them out (e.g. *twisted band* when it's really a smooth sheet with holes). Mark best guesses by ending `plain` with "(I think)".
3. Write a config (in a temp or scratch folder), then build the page next to the image:
   ```json
   {
     "title": "Banking app onboarding shot",
     "image": "onboarding.png",
     "said": "clean but warm",
     "summary": "A **calm, low-density** mobile screen: one large number, soft rounded cards, warm neutral greys.",
     "regions": [ {"id": 1, "label": "balance figure", "box": [0.12, 0.18, 0.5, 0.1]} ],
     "dimensions": [
       {"name": "Hierarchy", "terms": [
         {"term": "Scale contrast", "plain": "one element is far bigger than everything else", "regions": [1],
          "prompt": "strong scale contrast: one hero figure ~4x body size"},
         {"term": "Busy dashboard", "plain": "many equal-weight widgets: not what this is", "near_miss": true} ]}
     ]
   }
   ```
   - `box` = `[x, y, w, h]` as fractions of the image. Measure from crops, not guesses. Draw 3–6 regions for the parts that carry the look; terms about the whole image (palette, negative space) need no region. `plain` = at most ~14 words of everyday language, in the user's language. `prompt` = the build-prompt fragment for when they keep the term. `summary` is one or two sentences; `**bold**` works in it.
   - `"image"` is a path **relative to the output page**, not to the config. Build the page in the same folder as the image. If the image is outside the project (e.g. in Downloads), copy it into the project first, because Sticky only opens files inside an open folder.
   - `python3 "${CLAUDE_SKILL_DIR}/scripts/make_page.py" reference --config cfg.json --out "<image dir>/<name>.reference.html"`, then keep the config (see "Keep the config").
   - A full example: `examples/poster.reference.json` in the Hunch repo (in a plugin install: `${CLAUDE_SKILL_DIR}/../../examples/`; otherwise https://github.com/gustavberthelsen/hunch/tree/main/examples).
4. **Open it yourself** (see "Opening pages"), and tell them in 2 lines: mark Keep / Don't care / Avoid, use **Point at something** for anything they like but can't name, then press **Save brief** and say "done".
5. **Read the result:** `result.py --file "<card>.html"`. For every **point** box, run `crop.py` and look at it, then name it: that's the translation. Present the result: kept terms → build prompt, avoided terms → explicit negatives, points → "P1 is *thin-film iridescence*: the oil-slick sheen on the fold. Right?"
6. **Teach-back**, then build. Write lexicon entries (see "After every translation").

## Mode B: Compare variants (`/hunch:compare`, or offered when feedback is vague)

1. **Pick 1 dimension** (2 at most) that the feedback most likely concerns, and the 3–4 readings of it. Example for "looks flat" on a card UI: *elevation* (it floats) · *tonal contrast* (wider dark-to-light range) · *glass layering* (colour behind a frosted surface) · current. Always include **current** as a baseline unless it's obviously wrong.
2. **Make the variants parametric.** The page loads the same source N times in iframes and sets values in each. The source must expose its parameters:
   - Simplest: add a tiny hook to the source: `window.__tweak = { apply(o){…}, get(path){…}, ready: true }`. For CSS pages, `apply` sets CSS custom properties: `for (const k in o) document.documentElement.style.setProperty(k, o[k])`, with paths like `--radius` and `"unit": "px"` on the control. See `examples/plan-card.html` in the Hunch repo.
   - For a JS app with a settings object (e.g. three.js), use dotted `path`s into `window` (`"APP.look.rim"`) plus `hooks`: `[prefix, functionPath]` pairs called after a matching path changes (`[["APP.shape", "rebuild"], ["*", "render"]]`). Pages that expose `window.camera` and `window.controls` get a "rotate together" toggle.
   - Or give each variant its own `src` file (static alternatives; sliders then don't apply).
3. Config (full example: `examples/plan-card.compare.json` in the Hunch repo, next to `plan-card.html`):
   ```json
   {
     "title": "Plan card: what does 'flat' mean?",
     "said": "the card looks flat",
     "dimension": "Surface",
     "question": "Which one is closest to what you mean?",
     "source": "plan-card.html", "query": "headless=1", "aspect": "4/3",
     "variants": [
       {"id": "A", "term": "Current", "plain": "as it is now", "set": {}},
       {"id": "B", "term": "Elevation", "plain": "the card floats above the page, with a soft shadow", "set": {"--elevation": 0.9}}
     ],
     "controls": [
       {"path": "--elevation", "term": "Elevation", "plain": "how far the card floats", "min": 0, "max": 1, "step": 0.01}
     ]
   }
   ```
   - `query`: `headless=1` stops Sticky's note overlay from loading inside each tile. Add the source's own "hide UI" flag here if it has one.
   - `source` / `src` paths are relative to the output page: build it in the source's folder.
   - `python3 "${CLAUDE_SKILL_DIR}/scripts/make_page.py" compare --config cfg.json --out "<source dir>/<name>.compare.html"`, then keep the config (see "Keep the config").
4. **Check before showing.** `node "${CLAUDE_SKILL_DIR}/scripts/shoot.mjs" --file <page> --viewport 1600x1000 --full` (add `--wait 3000` for WebGL), then Read the PNG it prints. The variants must be **visibly different at tile size**. If two look alike, exaggerate the values: a compare page that needs squinting is useless. Fix any console errors it lists. Exit code 3 means Playwright is missing: skip the check, and mention the install line it printed once.
5. **Open it yourself** (see "Opening pages"). Tell them in 2 lines: pick the closest (keys 1–4 work), fine-tune with the sliders, optionally say in their own words what's different or which is the odd one out, then **Use this**.
6. **Read the result:** `result.py --file "<page>.html"`. Translate: "You picked **B, elevation**, and pushed it to 0.9. So by 'flat' you mean *the card doesn't separate from the page*, not low contrast." If they wrote words, those words go in the lexicon's "You say" column. If they picked **none**, ask one question about the odd one out, then make a second round with new readings (max 2 rounds, then talk it through).
7. Apply the picked values to the real source (only the paths they chose or tuned), then do the teach-back.

## Mode C: Translate in chat

Use **one** AskUserQuestion. Header = their phrase. 2–4 options, each with `label` = the technical term (≤5 words) and `description` = plain meaning + what you'd change. Add an ASCII `preview` only when shape or layout differences can be drawn. Put the most likely reading first, marked "(likely)" if the lexicon or context suggests it. Their answer is a lexicon entry.

## Teach-back (always, all modes, before building)

One line: **"I'll change <term> (<plain meaning>) so that <visible effect>. Not touching <nearby thing they might confuse it with>."**
E.g. "I'll raise the **elevation** (the card floats, with a soft shadow) so it separates from the page. Not touching the colours." This catches misreadings before any code is written.

## After every translation: write it down

1. **Lexicon** (no approval needed, since it records what they just confirmed):
   - Confirmed an existing row → `lexicon.py bump N --evidence "<file>, <date>"`
   - New phrase → `lexicon.py add --says "<their exact words>" --means "<terms + plain meaning>" --context 3d|web|dash --evidence "<file/date>" --conf MED`
   - Inferred but not confirmed → `--conf LOW`
   - They contradict a stored meaning → `lexicon.py contradict N --note "..."` and tell them in one line.
   - A prompt term that clearly moved the result toward what they wanted → `lexicon.py word --term ... --effect ... --context ... --evidence ...`
   - A phrase that turned out to have several meanings → `lexicon.py ambiguous --phrase ... --meanings "(a) … · (b) …"`
   - When a visual task is done ("that's it"), log how many feedback rounds it took: `lexicon.py rounds --task "<short name>" --n N --context 3d|web|dash`. The number should go down over time.
2. **Glossary:** if a term they kept or picked isn't in the data folder's `glossary.html` yet, add one entry to its `TERMS` array (see the comment at the top of that array). Use `demo` if a built-in demo fits, else `crop` with a crop saved to `crops/` in the data folder. Set `mine: true`.
3. **Taste profile:** don't write it directly from a single session, except for an explicit "always / never / I love / I hate" from them (`observed`, with evidence). Promotion to `stable` happens in `/hunch-review`.
4. Close with **"Words for next time:"** and 1–3 terms with plain meanings, so they pick up the vocabulary. Skip it if there's nothing new.

## Keep the config

Copy each page's config to `<page dir>/.review/<page stem>.config.json` (e.g. `.review/hero.compare.config.json`), so the page can be rebuilt or tweaked later with make_page.py. Results land beside it: `.review/<page stem>/choice.json` or `brief.json`.

## Opening pages

**Always open the page yourself.** A page opened as a plain file can't save, and a compare page can't even set its variants, because browsers isolate `file://` frames.
- `python3 "${CLAUDE_SKILL_DIR}/scripts/open_page.py" "<abs page path>"` opens it in a Sticky tab in VS Code, where saving works.
  - Exit 4: Sticky is missing or older than 0.3.0. Pass on its message (install from https://github.com/gustavberthelsen/sticky/releases/latest).
  - Exit 5, or no tab appears: ask them to right-click the file in VS Code's Explorer → **Review with Claude**.
  - Sticky only opens files inside a folder that is open in VS Code, so build pages inside the project.
- The page shows a badge: **Connected** (it saves for you) or **Not connected**.
- Results reach you by the first route that works (`templates/deliver.js`): the Sticky server (then `result.py` reads them), the Claude chat input in VS Code, their clipboard, or a "Copy this to Claude" dialog with a download. So they may paste a block starting `[reference brief "<path>"]` or `[compare result "<path>"]`, which has their comments first and then Keep / Avoid / picks. They may also give you the path of a downloaded `*.brief.json` / `*.choice.json`, which `result.py --file` reads too. Treat all of these like a saved result.
- Marks and comments autosave in the browser and come back when the page is reopened the same way.
- The glossary is a plain page: open `glossary.html` from the data folder in any browser.

## Rules

1. **Recognition over description.** Never answer vague feedback with "can you be more specific?". Offer readings instead.
2. **One dimension per compare**, 4 variants max, every variant labelled with the term it tests plus a plain line. A baseline is included.
3. **Visible differences only.** Screenshot-check compare pages before showing them.
4. **Their words are data.** Store their exact phrasing, in whatever language, in "You say". Never "correct" it.
5. **Honest vocabulary.** `VOCABULARY.md` is a starting point, not a whitelist: use any established term people in that field would recognise. Never coin a word of your own or present a description as if it were a term. If you're unsure a term is right, say so ("I think this is called *anisotropic highlight*; worth checking").
6. **Cheap first:** lexicon hit > Mode C > Mode B > Mode A.
7. Write configs to a temp or scratch folder and pages next to the source. The templates carry their own style (dark-first, light toggle); don't restyle them per use.

## Learned rules
- Depth-dependent effects (depth fade, fog) are nearly invisible when the object faces the camera almost flat: a depth-fade variant can look identical to the baseline. Check the screenshot, and if the effect is invisible, offer it as a slider instead of a variant.
- Pass query flags with a value (`headless=1`), not bare (`headless`): some servers ignore bare flags, and then the note overlay loads inside every tile.
- Don't leave opening a page to the user: a plain-file open can't save, and a compare page can't set its variants. Open it with open_page.py.
- Before the user types more than a line into a page, make sure it shows **Connected**. If it can't be, offer to take their notes in chat instead: words typed into a disconnected page can be lost.
- Turn a saved Reference Card brief into a brief file the user can point at: an ID on every item, grouped by dimension (F1 Form, R1 Rendering, L1 Light & colour…). Name each region rather than numbering it, put the user's own words first (they win if they conflict with a term), and list conflicts as open questions (Q1…). A single semicolon-joined Keep line is for a build prompt, not for people. _(retro 2026-12-16)_
- If the user marks (nearly) everything Keep, ask for their top 3 must-haves before building: the card doesn't rank, and conflicts have no tie-breaker otherwise. _(retro 2026-12-16)_
