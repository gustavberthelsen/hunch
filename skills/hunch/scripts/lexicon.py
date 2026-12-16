#!/usr/bin/env python3
"""Read and update the user's Visual Lexicon (lexicon.md) in the Hunch data folder.

  lexicon.py where                                          print the data folder ($HUNCH_DIR, else ~/.hunch)
  lexicon.py init                                           create the data folder from the starter files (never overwrites)
  lexicon.py find  <words...> [--context 3d|web|dash|any]   rows whose phrase or meaning mention any word
  lexicon.py list  [--context C] [--min-conf LOW|MED|HIGH]
  lexicon.py add   --says "..." --means "..." --context C --evidence "..." [--conf LOW|MED|HIGH]
  lexicon.py bump  N [--evidence "..."]                     meaning confirmed again: count+1, conf rises
  lexicon.py contradict N --note "..."                       new evidence disagrees: conf -> LOW, flagged
  lexicon.py word  --term "..." --effect "..." --context C --evidence "..."   add to "Words that worked"
  lexicon.py ambiguous --phrase "..." --meanings "(a) ... · (b) ..." [--seen "..."]
  lexicon.py rounds [--task "..." --n N [--context C]]      log feedback rounds for a visual task, or show the trend
  lexicon.py promote                                        rows ready for the taste profile, and contradicted rows

Only the tables under "## Phrases", "## Words that worked", "## Ambiguous phrases" and "## Feedback rounds"
are touched; everything else in the file is kept as it is. Any command except `where` creates the data
folder first if it doesn't exist yet.
"""
import argparse, datetime, os, re, shutil, sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr):                      # UTF-8 output on every OS (Windows pipes default to cp1252)
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

TEMPLATES = Path(__file__).resolve().parent.parent / "templates"
STARTERS = ("lexicon.md", "taste-profile.md", "glossary.html")
CONF_ORDER = {"LOW": 0, "MED": 1, "HIGH": 2}
TODAY = datetime.date.today().isoformat()
ROUNDS_HEADING = "## Feedback rounds"
ROUNDS_SECTION = f"""
{ROUNDS_HEADING} (per visual task; should go down over time)

| Date | Task | Rounds | Context |
|---|---|---|---|
"""


def data_dir():
    d = os.environ.get("HUNCH_DIR", "").strip()
    return Path(d).expanduser() if d else Path.home() / ".hunch"


def init(folder, quiet=False):
    """Create the data folder and copy in any starter file that is missing. Returns the files created."""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "crops").mkdir(exist_ok=True)
    made = []
    for name in STARTERS:
        if not (folder / name).exists():
            shutil.copyfile(TEMPLATES / name, folder / name)
            made.append(name)
    if made and not quiet:
        print(f"hunch: created {', '.join(made)} in {folder}", file=sys.stderr)
    return made


def split_row(line):
    cells = re.split(r"(?<!\\)\|", line.strip())
    return [c.strip() for c in cells[1:-1]]


def esc(s):
    return str(s).replace("\n", " ").replace("|", "\\|").strip()


def join_row(cells):
    return "| " + " | ".join(esc(c) if not isinstance(c, str) or "\\|" not in c else c for c in cells) + " |"


class Table:
    def __init__(self, lines, heading):
        self.lines, self.heading = lines, heading
        h = next((i for i, l in enumerate(lines) if l.strip().lower().startswith(heading.lower())), None)
        if h is None:
            sys.exit(f"lexicon: heading '{heading}' not found")
        i = h + 1
        while i < len(lines) and not lines[i].lstrip().startswith("|"):
            i += 1
        if i >= len(lines):
            sys.exit(f"lexicon: no table under '{heading}'")
        self.header_i = i
        self.cols = split_row(lines[i])
        j = i + 2                                   # skip the |---| separator
        while j < len(lines) and lines[j].lstrip().startswith("|"):
            j += 1
        self.first, self.end = i + 2, j             # data rows are lines[first:end]

    def rows(self):
        return [split_row(l) for l in self.lines[self.first:self.end]]

    def set_row(self, k, cells):
        self.lines[self.first + k] = join_row(cells)

    def append(self, cells):
        self.lines.insert(self.end, join_row(cells))
        self.end += 1


def has_heading(lines, heading):
    return any(l.strip().lower().startswith(heading.lower()) for l in lines)


def load(path):
    if not path.exists():
        sys.exit(f"lexicon: {path} not found")
    return path.read_text(encoding="utf-8").split("\n")


def save(path, lines):
    path.write_bytes("\n".join(lines).encode("utf-8"))     # LF on every OS


def show(cols, rows):
    for r in rows:
        print(" · ".join(f"{c}: {v}" for c, v in zip(cols, r) if v))


def norm(s):
    return re.sub(r"[^\w ]+", "", s.lower()).strip()


def col(cols, *names, suffix=None):
    low = [c.lower() for c in cols]
    for n in names:
        if n in low:
            return low.index(n)
    if suffix:
        for i, c in enumerate(low):
            if c.endswith(suffix):
                return i
    sys.exit(f"lexicon: column {names[0]!r} not found in {cols}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["where", "init", "find", "list", "add", "bump", "contradict", "word", "ambiguous",
                                    "rounds", "promote"])
    ap.add_argument("args", nargs="*")
    ap.add_argument("--file", type=Path, help="lexicon.md to use (default: <data folder>/lexicon.md)")
    for a in ("says", "means", "context", "evidence", "conf", "note", "term", "effect", "min-conf", "phrase", "meanings",
              "seen", "task", "n"):
        ap.add_argument("--" + a)
    o = ap.parse_args()

    if o.cmd == "where":
        print(data_dir())
        return
    if o.file is None:
        made = init(data_dir(), quiet=(o.cmd == "init"))
        if o.cmd == "init":
            print(f"{data_dir()}  ({'created ' + ', '.join(made) if made else 'already set up'})")
            return
        o.file = data_dir() / "lexicon.md"
    elif o.cmd in ("init",):
        sys.exit("lexicon init: uses the data folder; set HUNCH_DIR instead of --file")

    lines = load(o.file)
    P = Table(lines, "## Phrases")
    C_SAYS = col(P.cols, "you say", suffix=" says")
    C_MEANS = col(P.cols, "means (technical terms)", "means")
    C_CTX, C_EV, C_CNT, C_CONF, C_LAST = (col(P.cols, k) for k in ("context", "evidence", "count", "conf", "last"))

    def ctx_ok(r):
        return not o.context or r[C_CTX] in (o.context, "any") or o.context == "any"

    if o.cmd == "find":
        words = [norm(w) for w in o.args if norm(w)]
        if not words:
            sys.exit("lexicon find: give one or more words")
        hits = [r for r in P.rows() if ctx_ok(r) and any(w in norm(r[C_SAYS] + " " + r[C_MEANS]) for w in words)]
        show(P.cols, hits)
        A = Table(lines, "## Ambiguous phrases")
        amb = [r for r in A.rows() if any(w in norm(" ".join(r)) for w in words)]
        if amb:
            print("\nAMBIGUOUS (resolve with a compare page or one multiple-choice question):")
            show(A.cols, amb)
        if not hits and not amb:
            print("no match")
        return

    if o.cmd == "list":
        floor = CONF_ORDER.get((o.min_conf or "LOW").upper(), 0)
        show(P.cols, [r for r in P.rows() if ctx_ok(r) and CONF_ORDER.get(r[C_CONF], 0) >= floor])
        return

    if o.cmd == "add":
        for k in ("says", "means", "context", "evidence"):
            if not getattr(o, k):
                sys.exit(f"lexicon add: --{k} is required")
        conf = (o.conf or "MED").upper()
        if conf not in CONF_ORDER:
            sys.exit("lexicon add: --conf is LOW, MED or HIGH")
        says = o.says.strip().strip('"“”')
        for r in P.rows():
            if norm(r[C_SAYS]) == norm(says) and r[C_CTX] == o.context:
                print(f"exists as row #{r[0]} (same phrase and context). Use: bump {r[0]}  or  contradict {r[0]}")
                show(P.cols, [r])
                sys.exit(2)
        n = max([int(r[0]) for r in P.rows() if r[0].isdigit()] + [0]) + 1
        row = [""] * len(P.cols)
        row[0], row[C_SAYS], row[C_MEANS], row[C_CTX] = str(n), f'"{says}"', o.means, o.context
        row[C_EV], row[C_CNT], row[C_CONF], row[C_LAST] = o.evidence, "0" if conf == "LOW" else "1", conf, TODAY
        P.append(row)
        save(o.file, lines)
        print(f"added #{n}")
        return

    if o.cmd in ("bump", "contradict"):
        if not o.args:
            sys.exit(f"lexicon {o.cmd}: give the row number")
        for k, r in enumerate(P.rows()):
            if r[0] == o.args[0]:
                break
        else:
            sys.exit(f"lexicon: row #{o.args[0]} not found")
        if o.cmd == "bump":
            cnt = int(r[C_CNT] or 0) + 1
            r[C_CNT] = str(cnt)
            r[C_CONF] = "HIGH" if cnt >= 3 else ("MED" if r[C_CONF] == "LOW" else r[C_CONF])
            if o.evidence:
                parts = [p.strip() for p in r[C_EV].split(";") if p.strip()] + [o.evidence]
                r[C_EV] = "; ".join(parts[-3:])
        else:
            if not o.note:
                sys.exit("lexicon contradict: --note is required")
            r[C_CONF] = "LOW"
            r[C_EV] = f"{r[C_EV]}; CONTRADICTED {TODAY}: {o.note}"
            print("flagged LOW. Tell the user which meaning changed, and ask which one holds now.")
        r[C_LAST] = TODAY
        P.set_row(k, r)
        save(o.file, lines)
        show(P.cols, [r])
        if o.cmd == "bump" and r[C_CONF] == "HIGH" and int(r[C_CNT]) == 3:
            print("→ reached ×3 HIGH: candidate for taste-profile.md at the next /hunch-review")
        return

    if o.cmd == "word":
        for k in ("term", "effect", "context", "evidence"):
            if not getattr(o, k):
                sys.exit(f"lexicon word: --{k} is required")
        W = Table(lines, "## Words that worked")
        if any(norm(r[1]) == norm(o.term) for r in W.rows()):
            sys.exit("lexicon word: term already listed")
        n = max([int(r[0]) for r in W.rows() if r[0].isdigit()] + [0]) + 1
        W.append([str(n), o.term, o.effect, o.context, o.evidence])
        save(o.file, lines)
        print(f"added word #{n}")
        return

    if o.cmd == "ambiguous":
        if not o.phrase or not o.meanings:
            sys.exit("lexicon ambiguous: --phrase and --meanings are required")
        A = Table(lines, "## Ambiguous phrases")
        A.append([f'"{o.phrase.strip(chr(34))}"', o.meanings, o.seen or TODAY])
        save(o.file, lines)
        print("added ambiguous phrase")
        return

    if o.cmd == "rounds":
        if not has_heading(lines, ROUNDS_HEADING):           # lexicons made before this table existed
            while lines and not lines[-1].strip():
                lines.pop()
            lines.extend(ROUNDS_SECTION.split("\n"))
            if o.task:
                save(o.file, lines)
        R = Table(lines, ROUNDS_HEADING)
        if o.task:
            try:
                n = int(o.n)
                assert n >= 1
            except (TypeError, ValueError, AssertionError):
                sys.exit("lexicon rounds: --n must be a whole number of rounds (1 = right first time)")
            R.append([TODAY, o.task, str(n), o.context or ""])
            save(o.file, lines)
            print(f"logged: {o.task} = {n} round{'s' if n != 1 else ''}")
            return
        weeks = {}
        for r in R.rows():
            try:
                d, n = datetime.date.fromisoformat(r[0]), int(r[2])
            except (ValueError, IndexError):
                continue
            y, w, _ = d.isocalendar()
            weeks.setdefault(f"{y}-W{w:02d}", []).append(n)
        if not weeks:
            print("no feedback rounds logged yet")
            return
        for wk in sorted(weeks)[-8:]:
            v = weeks[wk]
            print(f"{wk}: {sum(v) / len(v):.1f} rounds on average over {len(v)} task{'s' if len(v) != 1 else ''}")
        return

    if o.cmd == "promote":
        profile = o.file.parent / "taste-profile.md"
        promoted = set(re.findall(r"lexicon #(\d+)", profile.read_text(encoding="utf-8"))) if profile.exists() else set()
        ready = [r for r in P.rows() if r[C_CONF] == "HIGH" and (r[C_CNT] or "0").isdigit() and int(r[C_CNT]) >= 3
                 and r[0] not in promoted]
        flagged = [r for r in P.rows() if "CONTRADICTED" in r[C_EV]]
        print(f"READY FOR THE TASTE PROFILE ({len(ready)}): count ≥ 3, HIGH, not yet cited as 'lexicon #N' in {profile.name}")
        show(P.cols, ready)
        print(f"\nCONTRADICTED ({len(flagged)}): ask which meaning holds now")
        show(P.cols, flagged)
        return


if __name__ == "__main__":
    main()
