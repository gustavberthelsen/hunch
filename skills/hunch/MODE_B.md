# Mode B: Compare variants (`/hunch:compare`, or offered when feedback is vague)

Read this file in full before building a compare page. Script paths are as in SKILL.md (`${CLAUDE_SKILL_DIR}/scripts/…`).

## Steps

1. **Pick 1 dimension** (2 at most) that the feedback most likely concerns, and the 3–4 readings of it. Example for "looks flat" on a card UI: *elevation* (it floats) · *tonal contrast* (wider dark-to-light range) · *glass layering* (colour behind a frosted surface) · current. Always include **current** as a baseline unless it's obviously wrong. Leave out readings that are already in the matching lexicon row's **Not** column: they have been ruled out before.
2. **Make the variants parametric.** The page loads the same source N times in iframes and sets values in each. The source must expose its parameters:
   - Simplest: add a tiny hook to the source: `window.__tweak = { apply(o){…}, get(path){…}, ready: true }`. For CSS pages, `apply` sets CSS custom properties: `for (const k in o) document.documentElement.style.setProperty(k, o[k])`, with paths like `--radius` and `"unit": "px"` on the control. See `examples/plan-card.html` in the Hunch repo.
   - For a JS app with a settings object (e.g. three.js), use dotted `path`s into `window` (`"APP.look.rim"`) plus `hooks`: `[prefix, functionPath]` pairs called after a matching path changes (`[["APP.shape", "rebuild"], ["*", "render"]]`). Pages that expose `window.camera` and `window.controls` get a "rotate together" toggle.
   - Or give each variant its own `src` file (static alternatives; sliders then don't apply).
   - **UI variants get real, worst-case content**: the longest real name, a two-line title, a full list, the empty state. Why: tidy placeholder text makes every variant look fine and hides the difference they're judging.
3. **Config** (full example: `examples/plan-card.compare.json` in the Hunch repo, next to `plan-card.html`):
   ```json
   {
     "title": "Plan card: what does 'flat' mean?",
     "said": "the card looks flat",
     "dimension": "Surface",
     "question": "Which one is closest to what you mean?",
     "source": "plan-card.html", "query": "headless=1", "aspect": "4/3",
     "view": "flip",
     "variants": [
       {"id": "A", "term": "Current", "plain": "as it is now", "set": {}},
       {"id": "B", "term": "Elevation", "plain": "the card floats above the page, with a soft shadow", "set": {"--elevation": 0.9}}
     ],
     "controls": [
       {"path": "--elevation", "term": "Elevation", "plain": "how far the card floats", "min": 0, "max": 1, "step": 0.01}
     ]
   }
   ```
   - `view`: `"flip"` shows one variant at a time at full width, switched instantly with keys 1–6 or ←/→. `"tiles"` shows them side by side. Use **flip for web and dashboard UI**: spacing, type size and density only read correctly at real size. Use **tiles for 3D and overall look**, where seeing them together is the point. The user can switch views on the page. Default: tiles.
   - `query`: `headless=1` stops Sticky's note overlay from loading inside each tile. Add the source's own "hide UI" flag here if it has one.
   - `source` / `src` paths are relative to the output page: build it in the source's folder.
   - `python3 "${CLAUDE_SKILL_DIR}/scripts/make_page.py" compare --config cfg.json --out "<source dir>/<name>.compare.html"`, then keep the config (SKILL.md, "Keep the config").
4. **Check before showing.** `node "${CLAUDE_SKILL_DIR}/scripts/shoot.mjs" --file <page> --viewport 1600x1000 --full` (add `--wait 3000` for WebGL), then Read the PNG it prints. The variants must be **visibly different at the size they're shown**. If two look alike, exaggerate the values: a compare page that needs squinting is useless. Fix any console errors it lists. Exit code 3 means Playwright is missing: skip the check, and mention the install line it printed once.
5. **Open it yourself** (SKILL.md, "Opening pages"). Tell them in 2 lines: pick the closest (keys 1–4 work), fine-tune with the sliders, **Pin** any state worth coming back to, optionally say in their own words what's different or which is the odd one out, then **Use this**.
6. **Read the result:** `result.py --file "<page>.html"`. Translate: "You picked **B, elevation**, and pushed it to 0.9. So by 'flat' you mean *the card doesn't separate from the page*, not low contrast." Record:
   - their words → the lexicon's "You say" column;
   - the picked term **with its tuned values** → Means ("elevation ≈ 0.9: card floats with a soft shadow"). Why: a value survives into the next build, an adjective gets reinterpreted;
   - the variants they didn't pick → `--not`;
   - their odd-one-out reason or words about why → `--why`.
   If they picked **none**, ask one question about the odd one out, then make a second round with new readings.
7. Apply the picked values to the real source (only the paths they chose or tuned), then do the teach-back.

**Two rounds, then stop.** If a second round doesn't converge, don't build a third round of the same kind: on 3D, generative or illustrative work, propose the generator hand-off (SKILL.md). On UI, talk it through.

## Generator pages

A generator is a compare page whose source draws from a **seed** plus knobs:
- The source renders as a pure function of its settings: every random choice comes from a seeded PRNG (e.g. mulberry32) initialised from `settings.seed`, never a bare `Math.random()`. Why: a saved config must redraw exactly the picture that was saved.
- Add a control `{"path": "seed", "term": "Variation", "seed": true}` (use the same path style as the other controls: `"APP.seed"` for a settings object). The page shows a **New variation** button (key `N`) that sets a fresh random seed on the selected tile.
- One knob per term they kept on a card, or per term in the lexicon row: `term` = the vocabulary word, `plain` = what it does. Give every knob tested min/max values that never produce a broken render.
- Variants = 2–3 modes (discrete directions: which motif carries the piece), not tints of one idea.
- They click for new variations, Pin the good ones, compare pins, then **Use this**. `choice.json` holds the full config (seed included), and so does every pin.

## Learned rules
- Depth-dependent effects (depth fade, fog) are nearly invisible when the object faces the camera almost flat: a depth-fade variant can look identical to the baseline. Check the screenshot, and if the effect is invisible, offer it as a slider instead of a variant.
- Pass query flags with a value (`headless=1`), not bare (`headless`): some servers ignore bare flags, and then the note overlay loads inside every tile.
