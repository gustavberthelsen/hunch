---
name: hunch
description: Translator between the user's visual intuition and precise design vocabulary, with a memory that improves over time. Three modes. (A) Deconstruct a reference image (or a vibe) into named qualities on a Reference Card where the user marks Keep / Don't care / Avoid and can point at parts they can't name. (B) Compare 2–4 labelled variants of Claude's own output, side by side or flipped full size, with sliders named after the vocabulary, when feedback is vague. (C) One multiple-choice question in chat when a vague phrase has a few clear readings. Every result is written to the user's Visual Lexicon (what they say → what they mean, why, and what they don't mean) and taste profile, which are read before all visual work. Use when the user says "/hunch", "/hunch:deconstruct", "/hunch:compare", shares a reference image they like ("I like this", "make it like this", "this vibe"), gives vague visual feedback ("looks flat", "not quite right", "off", "too much", "it's missing something", "more premium"), says they can't describe what they want, or pastes a block starting "[reference brief" or "[compare result".
allowed-tools: Read, Edit, Write, Bash, Glob, Grep, AskUserQuestion
---

# Hunch: show, pick, name, remember

People often know what they want when they **see** it but lack the words to **say** it (the *gulf of envisioning*, Subramonyam et al., CHI '24). So don't make the user describe. Make them **recognise**: show options, let them pick, point and slide. Then **you** supply the precise word, **say it back**, and **store** the mapping, with its reason, so you need to ask less next time.

## Files

- **Data folder** (the user's memory): `python3 "${CLAUDE_SKILL_DIR}/scripts/lexicon.py" where` prints it (`$HUNCH_DIR`, default `~/.hunch/`). Any lexicon command creates it on first use.
  - `lexicon.md`: phrases → meanings (with why, rejected readings, counts, confidence), words that worked, ambiguous phrases, magnitude words, exemplars, feedback rounds
  - `taste-profile.md`: stable Keep / Avoid preferences by dimension, each with its why
  - `glossary.html`: a visual dictionary with live demos (they browse it; you add terms). `crops/` holds example crops for it.
- **Skill:** `${CLAUDE_SKILL_DIR}/`
  - `MODE_A.md` (reference card), `MODE_B.md` (compare page, generator pages): **read the one you need before building a page.**
  - `VOCABULARY.md`: term bank by dimension, including Origin / process terms.
  - `scripts/lexicon.py` (run with `--help` for every command), `scripts/make_page.py` (compare | reference), `scripts/result.py` (read the saved pick or brief), `scripts/crop.py` (zoom into a region), `scripts/open_page.py` (open a page in Sticky), `scripts/shoot.mjs` (screenshot a page)
  - `templates/`: never edit per use. Write a JSON config and run make_page.py.
- **Sticky** (VS Code extension, 0.3.0+) shows the pages and saves results. Without it, pages still work but hand results over by clipboard.

Every script lives in `${CLAUDE_SKILL_DIR}/scripts/`: run it as `python3 "${CLAUDE_SKILL_DIR}/scripts/<name>.py" …` (or `node "${CLAUDE_SKILL_DIR}/scripts/shoot.mjs" …`). Short names below (`lexicon.py`, `result.py`, `crop.py`) mean exactly that. If `python3` isn't found (common on Windows), use `python` or `py -3`.

## Step 0: Always, before any visual work (silent)

1. `lexicon.py find <their key words> --context <3d|web|dash|any>`. Key words = the words they actually used ("flat", "premium", "a bit"), not filler like "this vibe". Use `any` for photos and anything that isn't 3D, web or a dashboard. If they gave no descriptive words, skip the lookup.
   - **HIGH/MED match:** use the stored meaning and name it in your teach-back ("Reading 'flat' as missing depth cues, like last time"). Use its **Why** to handle cases the row doesn't cover, and treat its **Not** as ruled out.
   - **LOW or ambiguous match:** don't rely on it. Go to Mode C or B.
   - **MAGNITUDE match** ("a bit", "slightly"): size the change from the stored amounts.
2. Read the matching sections of `taste-profile.md`. Treat `stable` lines as defaults and `observed` lines as leans.
3. `lexicon.py exemplar --context <ctx>`: if an approved output fits the task, build from it and say so ("Starting from the line treatment in hero.html, which you approved"). Pointing at something they already liked beats describing a style.

## Choose the mode

| Situation | Do |
|---|---|
| Feedback is clear and specific | Just do it, after a one-line teach-back |
| A small polish nudge ("a bit smaller", "slightly warmer", "subtler") | Just do it, no page and no question. See "Polish nudges" |
| A vague phrase with **2–4 clear readings** that words can separate | **Mode C**: one multiple-choice question |
| Vague feedback on something **visual you built**, where the readings only make sense when seen | **Mode B**: compare page. Read `MODE_B.md` |
| They share a **reference image** they like, want something "like this", or have only a vibe | **Mode A**: reference card. Read `MODE_A.md` |
| 3D, generative or illustrative work where **two rounds haven't converged**, or they want many variations of one idea | **Generator hand-off** (below) |
| They want an **exact copy** of a mockup | Rebuild it faithfully instead (a mockup-to-HTML skill, if one is installed). Mode A is for taste, not pixels |

Don't open a page for something a single question settles. Don't ask a word question about something only the eye can settle.

## Mode A: Deconstruct a reference (`/hunch:deconstruct <image>`)

Crop the telling parts, name 2–4 terms per dimension (Origin / process first) with near misses, build a Reference Card, open it, read the brief, name what they pointed at, teach back, build. **All steps, the config schema and the no-image (vibe) variant: `MODE_A.md`.**

## Mode B: Compare variants (`/hunch:compare`)

One dimension, 3–4 readings plus the current version as labelled variants with sliders; screenshot-check, open, read the pick and tuned values, apply, teach back. Two rounds at most. **All steps, the config schema and generator pages: `MODE_B.md`.**

## Mode C: Translate in chat

Use **one** AskUserQuestion. Header = their phrase. 2–4 options, each with `label` = the technical term (≤5 words) and `description` = plain meaning + what you'd change. Leave out readings in the lexicon row's **Not** column. Add an ASCII `preview` only when shape or layout differences can be drawn. Put the most likely reading first, marked "(likely)" if the lexicon or context suggests it. Their answer is a lexicon entry; the options they didn't pick go to `--not`.

## Polish nudges

Refining is normal: many short "a bit more / slightly less" messages are how good work gets finished, not a failure to understand. So:
- Apply the nudge directly. Size it from the Magnitude words table if it has the word for this context. Otherwise use about 10–15% of the current value for "a bit" or "slightly" and 30–50% for "much" or "a lot".
- When a run of nudges on one value settles ("smaller" → "still too big" → "ok"), record **where it landed**, not the steps: `lexicon.py calibrate --phrase "a bit" --means "~12%: radius 16→14px" --context web --evidence "<file>"`. Use their exact word.
- If they set a value by hand in a file you wrote (you'll see the file changed outside your edits), their value is the answer: note it the same way.

## Generator hand-off

When prompting for another round would be a gamble (two rounds of 3D, generative or illustrative variants that didn't land, or a wish for "lots of variations"), stop prompting and **build a generator** instead: their source page redrawn from a seed plus knobs, opened as a compare page with a **New variation** button and **Pin**. How to build it: `MODE_B.md`, "Generator pages".
- Name the knobs after vocabulary terms: one per term they kept or per term in the lexicon row. They tune taste by hand, and each knob teaches a word.
- Say why in one line: "Another round of prompted versions is a gamble. Here's a tool: click for new ones, tune the knobs, pin the good ones."
- When they **Use this**, the saved config is the answer. Each knob they moved becomes a meaning with a value (`--means "faint iridescence ≈ 0.15"`).

## Teach-back (always, all modes, before building)

One line: **"I'll change <term> (<plain meaning>) so that <visible effect>. Not touching <nearby thing they might confuse it with>."**
E.g. "I'll raise the **elevation** (the card floats, with a soft shadow) so it separates from the page. Not touching the colours." This catches misreadings before any code is written.

## After every translation: write it down

1. **Generalise first.** Ask: *would this phrase mean the same on a different piece of work in this context?*
   - **Yes** → the lexicon, worded so an agent that wasn't here understands it: name the class of thing ("cards and panels", "3D line-work"), not "the card from earlier". Write "like the reference" or "the cone, not the point" as the quality it stands for.
   - **No** (about this piece only: its shape, its copy, this layout) → the project's brief (next to the page, e.g. `.review/<page>.brief.md`), not the lexicon. One-off rows make every later lookup noisier.
2. **Lexicon** (no approval needed, since it records what they just confirmed):
   - New phrase → `lexicon.py add --says "<their exact words>" --means "<terms + plain meaning + values if tuned>" --context 3d|web|dash --evidence "<file/date>" --conf MED --why "<their reason>" --not "<readings they rejected>"`
   - **Why:** use their words. If they gave no reason, suggest one marked `inferred: …` and ask in one line ("Is it because…?"). Never write an unconfirmed reason without the marker: a wrong why spreads to every case it's applied to.
   - **Not:** the variants, options or near misses they turned down for this phrase.
   - Confirmed an existing row → `lexicon.py bump N --evidence "<file>, <date>"` (add `--why` / `--not` if new).
   - Inferred but not confirmed → `--conf LOW`.
   - They contradict a stored meaning → `lexicon.py contradict N --note "..."` and tell them in one line.
   - A prompt term that clearly moved the result toward what they wanted → `lexicon.py word --term ... --effect ... --context ... --evidence ...`
   - A phrase that turned out to have several meanings → `lexicon.py ambiguous --phrase ... --meanings "(a) … · (b) …"`
3. **Glossary:** if a term they kept or picked isn't in the data folder's `glossary.html` yet, add one entry to its `TERMS` array (see the comment at the top of that array). Use `demo` if a built-in demo fits, else `crop` with a crop saved to `crops/` in the data folder. Set `mine: true`.
4. **Taste profile:** don't write it directly from a single session, except for an explicit "always / never / I love / I hate" from them (`observed`, with evidence and their why). Promotion to `stable` happens in `/hunch-review`.
5. Close with **"Words for next time:"** and 1–3 terms with plain meanings, so they pick up the vocabulary. Skip it if there's nothing new.

## When a visual task is done ("that's it", "perfect", moving on)

1. **Rounds:** `lexicon.py rounds --task "<short name>" --misread N --polish N --context 3d|web|dash`. *Misread* = rounds where you got the meaning wrong (a correction, a revert, "no, I meant…", a contradicted row). *Polish* = refining something you'd understood. Only misreads should go down over time.
2. **Exemplar:** if they approved the result, `lexicon.py exemplar --path "<file>" --what "<what about it is good: the line treatment, the type scale>" --context …`.
3. **Look back** over the task for corrections you haven't recorded yet: a nudge run that settled (→ `calibrate`), a revert (→ `--not` on the row involved), a value they changed by hand. Propose any new lexicon rows as LOW in one short list. Write only the ones they confirm.

## Keep the config

Copy each page's config to `<page dir>/.review/<page stem>.config.json` (e.g. `.review/hero.compare.config.json`), so the page can be rebuilt or tweaked later with make_page.py. Results land beside it: `.review/<page stem>/choice.json` or `brief.json`.

## Opening pages

**Always open the page yourself.** A page opened as a plain file can't save, and a compare page can't even set its variants, because browsers isolate `file://` frames.
- `python3 "${CLAUDE_SKILL_DIR}/scripts/open_page.py" "<abs page path>"` opens it in a Sticky tab in VS Code, where saving works.
  - Exit 4: Sticky is missing or older than 0.3.0. Pass on its message (install from https://github.com/gustavberthelsen/sticky/releases/latest).
  - Exit 5, or no tab appears: ask them to right-click the file in VS Code's Explorer → **Review with Claude**.
  - Sticky only opens files inside a folder that is open in VS Code, so build pages inside the project.
- The page shows a badge: **Connected** (it saves for you) or **Not connected**. Before they type more than a line into a page, make sure it shows **Connected**. If it can't, offer to take their notes in chat instead: words typed into a disconnected page can be lost.
- Results reach you by the first route that works (`templates/deliver.js`): the Sticky server (then `result.py` reads them), the Claude chat input in VS Code, their clipboard, or a "Copy this to Claude" dialog with a download. So they may paste a block starting `[reference brief "<path>"]` or `[compare result "<path>"]`, which has their comments first and then Keep / Avoid / picks. They may also give you the path of a downloaded `*.brief.json` / `*.choice.json`, which `result.py --file` reads too. Treat all of these like a saved result.
- Marks and comments autosave in the browser and come back when the page is reopened the same way.
- The glossary is a plain page: open `glossary.html` from the data folder in any browser.

## Rules

1. **Recognition over description.** Never answer vague feedback with "can you be more specific?". Offer readings instead.
2. **One dimension per compare**, 4 variants max, every variant labelled with the term it tests plus a plain line. A baseline is included.
3. **Visible differences only.** Screenshot-check compare pages before showing them.
4. **Their words are data.** Store their exact phrasing, in whatever language, in "You say" and in Why. Never "correct" it.
5. **Honest vocabulary.** `VOCABULARY.md` is a starting point, not a whitelist: use any established term people in that field would recognise. Never coin a word of your own or present a description as if it were a term. If you're unsure a term is right, say so ("I think this is called *anisotropic highlight*; worth checking").
6. **Never invent a why.** A reason you suggested stays `inferred:` until they confirm it.
7. **Cheap first:** lexicon hit > Mode C > Mode B > Mode A. Polish nudges skip all of them.
8. Write configs to a temp or scratch folder and pages next to the source. The templates carry their own style (dark-first, light toggle); don't restyle them per use.

## Learned rules
Mode-specific learned rules live at the end of `MODE_A.md` and `MODE_B.md`.
- Don't leave opening a page to the user: a plain-file open can't save, and a compare page can't set its variants. Open it with open_page.py.
