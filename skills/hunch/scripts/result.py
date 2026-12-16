#!/usr/bin/env python3
"""Print what the user saved on a compare page or reference card, compactly.

  result.py --file "<abs>/<name>.compare.html"     reads .review/<name>.compare/choice.json
  result.py --file "<abs>/<name>.reference.html"   reads .review/<name>.reference/brief.json
  result.py --file "~/Downloads/<x>.brief.json"     reads a file downloaded from the page
  [--kind choice|brief] [--json]

Exit code 3 = nothing saved yet (ask the user to press "Use this" / "Save brief", or to paste the clipboard).
"""
import argparse, json, sys, datetime
from pathlib import Path

for _s in (sys.stdout, sys.stderr):                      # UTF-8 output on every OS (Windows pipes default to cp1252)
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--file", required=True, type=Path)
    ap.add_argument("--kind")
    ap.add_argument("--json", action="store_true")
    o = ap.parse_args()
    f = o.file.expanduser().resolve()
    if f.suffix == ".json":                     # a file downloaded from the page's "Copy this to Claude" dialog
        p = f
        raw = json.loads(p.read_text(encoding="utf-8"))
        doc = raw if "data" in raw else {"saved": "downloaded", "data": raw}
        kind = o.kind or raw.get("kind") or doc["data"].get("kind") or ("brief" if ".brief" in f.name else "choice")
    else:
        kind = o.kind or ("brief" if ".reference" in f.name else "choice")
        p = f.parent / ".review" / f.stem / f"{kind}.json"
        if not p.exists():
            print(f"nothing saved yet ({p})")
            sys.exit(3)
        doc = json.loads(p.read_text(encoding="utf-8"))
    d = doc.get("data", {})
    age = datetime.datetime.now().timestamp() - p.stat().st_mtime
    print(f"saved {doc.get('saved')} ({int(age // 60)} min ago) → {p}")
    if o.json:
        print(json.dumps(d, ensure_ascii=False, indent=1))
        return
    if kind == "choice":
        if d.get("none_of_these"):
            print("PICKED: none of these")
        else:
            print(f"PICKED: {d.get('picked')} = {d.get('picked_term')}  ({d.get('picked_plain')})")
            if d.get("fine_tuned"):
                print("FINE-TUNED: " + ", ".join(f"{k}={v}" for k, v in d["fine_tuned"].items()))
        if d.get("odd_one_out"):
            oo = d["odd_one_out"]
            print(f"ODD ONE OUT: {oo['id']} ({oo['term']}) because: {oo.get('why') or '-'}")
        for pin in d.get("pins") or []:
            vals = ", ".join(f"{k}={v}" for k, v in (pin.get("values") or {}).items())
            print(f"PIN {pin.get('n')}: {pin.get('id')} = {pin.get('term')}  {vals}")
        print(f"SAID BEFORE: {d.get('said') or '-'}")
        print(f"THEIR WORDS: {d.get('words') or '-'}")
    else:
        for k in ("keep", "avoid", "dont_care"):
            items = d.get(k) or []
            print(f"{k.upper()} ({len(items)}): " + "; ".join(
                f"{i['dimension']}: {i['term']}" + (f" (why: {i['why']})" if i.get("why") else "") for i in items))
        print(f"UNDECIDED ({len(d.get('undecided') or [])}): " + "; ".join(d.get("undecided") or []))
        for dim, w in (d.get("words") or {}).items():
            print(f"WORDS · {dim}: {w}")
        if d.get("overall"):
            print(f"OVERALL: {d['overall']}")
        for pt in d.get("points") or []:
            print(f"POINT P{pt['n']} {pt['verdict']} box={pt['box']} note={pt.get('note') or '-'}  → crop.py to see it")


if __name__ == "__main__":
    main()
