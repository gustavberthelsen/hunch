#!/usr/bin/env python3
"""Build a compare page or a reference card from a JSON config.

  make_page.py compare   --config cfg.json --out "<dir>/<name>.compare.html"
  make_page.py reference --config cfg.json --out "<dir>/<name>.reference.html"

The config is validated (required keys, ids, ranges); the template is copied with the config inlined.
Paths inside the config (source, image) are relative to the output file.
"""
import argparse, json, sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr):                      # UTF-8 output on every OS (Windows pipes default to cp1252)
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

HERE = Path(__file__).resolve().parent.parent / "templates"
TEMPLATES = {"compare": HERE / "compare.html", "reference": HERE / "reference-card.html"}
MARK = '<script id="config" type="application/json">/*__CONFIG__*/</script>'
DELIVER = "/*__DELIVER__*/"   # slot for templates/deliver.js


def fail(msg):
    sys.exit("make_page: " + msg)


def check_compare(c, out_dir):
    if not c.get("variants"):
        fail("compare needs 'variants'")
    if not (2 <= len(c["variants"]) <= 6):
        fail("use 2–6 variants (4 is best)")
    ids = [v.get("id") for v in c["variants"]]
    if len(set(ids)) != len(ids) or not all(ids):
        fail("every variant needs a unique 'id'")
    for v in c["variants"]:
        if not v.get("term"):
            fail(f"variant {v.get('id')} needs a 'term' (the word it tests)")
        src = v.get("src") or c.get("source")
        if not src:
            fail(f"variant {v.get('id')}: no 'src' and no top-level 'source'")
        if not (out_dir / src.split("?")[0]).exists():
            fail(f"source not found next to the output: {src}")
    if c.get("view", "tiles") not in ("tiles", "flip"):
        fail("view is 'tiles' or 'flip'")
    for k in c.get("controls", []):
        for f in ("path", "term") if k.get("seed") else ("path", "term", "min", "max"):
            if f not in k:
                fail(f"control needs '{f}': {k}")
        if not k.get("seed") and k["min"] >= k["max"]:
            fail(f"control {k['path']}: min must be below max")
    if sum(1 for k in c.get("controls", []) if k.get("seed")) > 1:
        fail("use at most one seed control")
    for h in c.get("hooks", []):
        if not (isinstance(h, list) and len(h) == 2):
            fail("hooks are [prefix, functionPath] pairs, e.g. [\"APP.shape\", \"rebuild\"]")


def check_reference(c, out_dir):
    if c.get("image"):
        if not (out_dir / c["image"]).exists():
            fail(f"image not found next to the output: {c['image']}")
    elif c.get("regions"):
        fail("regions need an 'image' (a card without an image, for a vibe, has no regions)")
    if not c.get("dimensions"):
        fail("reference needs 'dimensions'")
    rid = {r.get("id") for r in c.get("regions", [])}
    for r in c.get("regions", []):
        b = r.get("box")
        if not (isinstance(b, list) and len(b) == 4 and all(0 <= x <= 1 for x in b)):
            fail(f"region {r.get('id')}: box must be [x, y, w, h] as fractions 0–1")
        if b[0] + b[2] > 1.001 or b[1] + b[3] > 1.001:
            fail(f"region {r.get('id')}: box runs off the image")
    for d in c["dimensions"]:
        if not d.get("name") or not d.get("terms"):
            fail("each dimension needs 'name' and 'terms'")
        for t in d["terms"]:
            if not t.get("term"):
                fail(f"a term in {d['name']} has no 'term'")
            for r in t.get("regions", []):
                if r not in rid:
                    fail(f"term '{t['term']}' points at unknown region {r}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kind", choices=TEMPLATES)
    ap.add_argument("--config", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    o = ap.parse_args()
    try:
        cfg = json.loads(o.config.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        fail(f"config unreadable: {e}")
    out = o.out.expanduser().resolve()
    (check_compare if o.kind == "compare" else check_reference)(cfg, out.parent)
    tpl = TEMPLATES[o.kind].read_text(encoding="utf-8")
    if tpl.count(MARK) != 1:
        fail("template marker missing")
    blob = json.dumps(cfg, ensure_ascii=False, indent=1).replace("</", "<\\/")
    deliver = (HERE / "deliver.js").read_text(encoding="utf-8")
    if tpl.count(DELIVER) != 1 or "</script" in deliver.lower():
        fail("deliver.js slot missing in template, or deliver.js contains </script>")
    page = tpl.replace(MARK, MARK.replace("/*__CONFIG__*/", blob)).replace(DELIVER, deliver)
    out.write_text(page, encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
