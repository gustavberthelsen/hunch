# Examples

Two ready-made pages, made for this repo (no third-party images):

| Page | What it shows | Built from |
|---|---|---|
| `plan-card.compare.html` | A compare page: "the card looks flat" as *elevation*, *tonal contrast* or *glass layering*, with sliders | `plan-card.compare.json` + `plan-card.html` (a CSS page with a `window.__tweak` hook) |
| `poster.reference.html` | A reference card for `poster.png`: typography, light, surface, composition and texture terms, with near misses and regions | `poster.reference.json` + `poster.png` (rendered from `poster.html`) |

Open one in VS Code with Sticky (right-click → **Review with Claude**), then pick or mark something and save. Ask Claude "read my result on examples/plan-card.compare.html" and it reads `.review/…/choice.json` back with the hunch skill.

Rebuild after changing a template or config:
```
python3 skills/hunch/scripts/make_page.py compare   --config examples/plan-card.compare.json --out examples/plan-card.compare.html
python3 skills/hunch/scripts/make_page.py reference --config examples/poster.reference.json  --out examples/poster.reference.html
node skills/hunch/scripts/shoot.mjs --file examples/poster.html --viewport 1600x1000 --wait 400 --out examples/poster.png
```
