# Mode A: Deconstruct a reference (`/hunch:deconstruct <image>`)

Read this file in full before building a Reference Card. Script paths are as in SKILL.md (`${CLAUDE_SKILL_DIR}/scripts/…`).

## Steps

1. **Look properly.** Read the image and get its size (`crop.py --image X --size`). Estimate boxes as fractions (pixel position ÷ the image size from `--size`), then crop 3–6 telling areas with `crop.py --image X --box x,y,w,h --out <scratch folder>/crop-N.png` and Read the crops. Adjust a box if the crop shows it's off. Detail words (moiré, hatching, grain, tint) come from crops, not from the thumbnail. If crop.py exits with code 3 (no Pillow or sips), work from the whole image.
2. **Go through every dimension** in `VOCABULARY.md` that applies. Skip what a still image can't show (e.g. Motion). For a mixed image, such as a page mockup with a 3D hero, cover only the part they pointed at unless they say otherwise. Typical sets:
   - **3D / generative**: Origin, Form, Rendering, Light & colour, Texture, Depth, Composition.
   - **Web / UI**: Origin, Layout, Hierarchy, Typography, Surface, Colour system, Density, plus Light & colour, Texture or Composition where they show.
   - **Photos** (interiors, products, fashion, places): Origin, Materials & finish, Light & colour, Form, Texture, Composition, Styling.
   - **Dashboards**: Encoding, Ink & emphasis, Layout, Colour.

   **Origin is always first** (except dashboards): name 1–3 processes or traditions that would produce this look (`VOCABULARY.md` §6: *risograph*, *string art*, *Swiss style*…), each with a `plain` line saying what that process does to the look. Why: a process name pulls in a whole set of consistent constraints at once, so it moves a build prompt further than any adjective. If nothing fits honestly, skip the dimension rather than force one.

   For each dimension, pick the **2–4 terms that actually describe this image**. A term outside the bank is fine when it's an established word people in that field use (e.g. *wood grain*, *patina*); see SKILL.md rule 5. Add 1–3 **near misses** (`"near_miss": true`): plausible words that do *not* fit, so they can rule them out (e.g. *twisted band* when it's really a smooth sheet with holes). Mark best guesses by ending `plain` with "(I think)".
3. **Write a config** (in a temp or scratch folder), then build the page next to the image:
   ```json
   {
     "title": "Banking app onboarding shot",
     "image": "onboarding.png",
     "said": "clean but warm",
     "summary": "A **calm, low-density** mobile screen: one large number, soft rounded cards, warm neutral greys.",
     "regions": [ {"id": 1, "label": "balance figure", "box": [0.12, 0.18, 0.5, 0.1]} ],
     "dimensions": [
       {"name": "Origin", "terms": [
         {"term": "Swiss style", "plain": "strict grid, one sans-serif, lots of white, big type for one thing",
          "prompt": "Swiss/International style: strict grid, single grotesk, asymmetric layout"} ]},
       {"name": "Hierarchy", "terms": [
         {"term": "Scale contrast", "plain": "one element is far bigger than everything else", "regions": [1],
          "prompt": "strong scale contrast: one hero figure ~4x body size"},
         {"term": "Busy dashboard", "plain": "many equal-weight widgets: not what this is", "near_miss": true} ]}
     ]
   }
   ```
   - `box` = `[x, y, w, h]` as fractions of the image. Measure from crops, not guesses. Draw 3–6 regions for the parts that carry the look; terms about the whole image (palette, negative space) need no region. `plain` = at most ~14 words of everyday language, in the user's language. `prompt` = the build-prompt fragment for when they keep the term. `summary` is one or two sentences; `**bold**` works in it.
   - `"image"` is a path **relative to the output page**, not to the config. Build the page in the same folder as the image. If the image is outside the project (e.g. in Downloads), copy it into the project first, because Sticky only opens files inside an open folder.
   - `python3 "${CLAUDE_SKILL_DIR}/scripts/make_page.py" reference --config cfg.json --out "<image dir>/<name>.reference.html"`, then keep the config (SKILL.md, "Keep the config").
   - A full example: `examples/poster.reference.json` in the Hunch repo (in a plugin install: `${CLAUDE_SKILL_DIR}/../../examples/`; otherwise https://github.com/gustavberthelsen/hunch/tree/main/examples).
4. **Open it yourself** (SKILL.md, "Opening pages"), and tell them in 2 lines: mark Keep / Don't care / Avoid (a Keep can take a one-line *why*), use **Point at something** for anything they like but can't name, then press **Save brief** and say "done".
5. **Read the result:** `result.py --file "<card>.html"`. For every **point** box, run `crop.py` and look at it, then name it: that's the translation. Present the result: kept terms → build prompt, avoided terms → explicit negatives, points → "P1 is *thin-film iridescence*: the oil-slick sheen on the fold. Right?"
6. **Teach-back**, then build. Write lexicon entries (SKILL.md, "After every translation"): a Keep with a why → `--why` in their words. Avoided terms and near misses they confirmed as wrong → `--not`.

## Without an image (a vibe only)

When they have mood words but no reference ("old-timey, hand-printed, warm"), and Step 0 finds nothing:
1. Keep their words verbatim as `said`. Don't upgrade them into your nearest cliché before they've seen options.
2. Work out the visual language behind the vibe: which process or tradition makes this look, what that process does to colour, texture and composition, and what its recurring patterns are called. For a broad vibe with several threads, research the threads in parallel.
3. Turn the findings into 5–10 **rules stated as constraints** ("at most 3 inks", "edges are never clean", "ink darkens where shapes overlap") plus the named patterns.
4. Put them on a Reference Card **without an image**: `"image"` left out, one dimension per thread, each rule a term with `plain` and `prompt`, plus near misses from neighbouring traditions. They mark Keep / Avoid before any code exists. Why: a rule is cheap to strike, a render is not.

If `make_page.py reference` refuses a config without an image, show the rules as one AskUserQuestion with multiSelect instead (Keep = ticked), and note the gap.

## Learned rules
- Turn a saved Reference Card brief into a brief file the user can point at: an ID on every item, grouped by dimension (F1 Form, R1 Rendering, L1 Light & colour…). Name each region rather than numbering it, put the user's own words first (they win if they conflict with a term), and list conflicts as open questions (Q1…). A single semicolon-joined Keep line is for a build prompt, not for people. _(retro 2026-12-16)_
- If the user marks (nearly) everything Keep, ask for their top 3 must-haves before building: the card doesn't rank, and conflicts have no tie-breaker otherwise. _(retro 2026-12-16)_
