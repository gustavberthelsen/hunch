#!/usr/bin/env python3
"""Read and update the user's Visual Lexicon (lexicon.md) in the Hunch data folder.

  lexicon.py where                                          print the data folder ($HUNCH_DIR, else ~/.hunch)
  lexicon.py init                                           create the data folder from the starter files (never overwrites)
  lexicon.py find  <words...> [--context 3d|web|dash|any]   rows whose phrase or meaning mention any word (+ magnitude words)
  lexicon.py list  [--context C] [--min-conf LOW|MED|HIGH]
  lexicon.py add   --says "..." --means "..." --context C --evidence "..." [--conf LOW|MED|HIGH] [--why "..."] [--not "..."]
  lexicon.py bump  N [--evidence "..."] [--why "..."] [--not "..."]   meaning confirmed again: count+1, conf rises
  lexicon.py contradict N --note "..."                       new evidence disagrees: conf -> LOW, flagged
  lexicon.py edit  N [--says ..] [--means ..] [--why ..] [--not ..] [--context ..]   reword a row (e.g. generalise it)
  lexicon.py retire N --note "..."                           move a row to "Retired" (one-off, wrong, merged); keeps its number
  lexicon.py word  --term "..." --effect "..." --context C --evidence "..."   add to "Words that worked"
  lexicon.py ambiguous --phrase "..." --meanings "(a) ... · (b) ..." [--seen "..."]
  lexicon.py calibrate --phrase "a bit" --means "~10%: radius 16→14px" --context C --evidence "..."   what a size word meant
  lexicon.py exemplar [--path "..." --what "..." --context C]   add an approved output to point at, or list them
  lexicon.py rounds [--task "..." --misread N --polish N [--context C]]   log feedback rounds, or show the trend
  lexicon.py promote                                        rows ready for the taste profile, and contradicted rows
  lexicon.py migrate                                        add the newer columns and tables to an older lexicon

--why: the reason in the user's words. If you suggest one yourself, start it with "inferred:" until they confirm it.
--not: readings they rejected (variants not picked, avoided near misses). Both are kept with the row.

Only the tables under the "##" headings above are touched; everything else in the file is kept as it is. Reading
never writes. Writing commands first add any newer column or table an older lexicon lacks (no data is lost).
Any command except `where` creates the data folder first if it doesn't exist yet.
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
MAGNITUDE_HEADING = "## Magnitude words"
EXEMPLARS_HEADING = "## Exemplars"
RETIRED_HEADING = "## Retired"
WHY, NOT = "Why", "Not (rejected readings)"
SECTIONS = {   # tables added at the end of a lexicon that predates them
    MAGNITUDE_HEADING: f"""
{MAGNITUDE_HEADING} (what "a bit", "slightly", "much" meant: where they landed)

| Word | Means | Context | Evidence | Count | Last |
|---|---|---|---|---|---|
""",
    EXEMPLARS_HEADING: f"""
{EXEMPLARS_HEADING} (approved outputs to point at: "build it like this one")

| # | Path | What about it | Context | Date |
|---|---|---|---|---|
""",
    ROUNDS_HEADING: f"""
{ROUNDS_HEADING} (per visual task. Misread = Claude got the meaning wrong: should go down. Polish = refining: fine)

| Date | Task | Misread | Polish | Context |
|---|---|---|---|---|
""",
    RETIRED_HEADING: f"""
{RETIRED_HEADING} (rows taken out of Phrases: one-off, wrong or merged. Numbers are never reused)

| # | You say | Means (technical terms) | Context | Note | Retired |
|---|---|---|---|---|---|
""",
}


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
        n = len(self.cols)
        return [(r + [""] * n)[:max(n, len(r))] for r in (split_row(l) for l in self.lines[self.first:self.end])]

    def set_row(self, k, cells):
        self.lines[self.first + k] = join_row(cells)

    def append(self, cells):
        self.lines.insert(self.end, join_row(cells))
        self.end += 1


    def remove(self, k):
        del self.lines[self.first + k]
        self.end -= 1


def has_heading(lines, heading):
    return any(l.strip().lower().startswith(heading.lower()) for l in lines)


def ensure_section(lines, heading):
    """Append a table that an older lexicon doesn't have yet. Returns True if it changed lines."""
    if has_heading(lines, heading):
        return False
    while lines and not lines[-1].strip():
        lines.pop()
    lines.extend(SECTIONS[heading].split("\n"))
    return True


def ensure_columns(lines, heading, names, after):
    """Insert missing columns (empty cells) right after column index `after`. Returns True if it changed lines."""
    T = Table(lines, heading)
    low = [c.lower() for c in T.cols]
    missing = [c for c in names if c.lower() not in low]
    if not missing:
        return False
    pos = after + 1
    n = len(T.cols)
    lines[T.header_i] = join_row(T.cols[:pos] + missing + T.cols[pos:])
    lines[T.header_i + 1] = "|" + "---|" * (n + len(missing))
    for i in range(T.first, T.end):
        r = (split_row(lines[i]) + [""] * n)[:max(n, len(split_row(lines[i])))]
        lines[i] = join_row(r[:pos] + [""] * len(missing) + r[pos:])
    return True


def migrate(lines):
    """Bring an older lexicon up to the current format, losslessly. Returns the list of changes."""
    done = []
    P = Table(lines, "## Phrases")
    if ensure_columns(lines, "## Phrases", [WHY, NOT], col(P.cols, "means (technical terms)", "means")):
        done.append("Phrases: Why and Not columns")
    if has_heading(lines, ROUNDS_HEADING):
        R = Table(lines, ROUNDS_HEADING)
        if ensure_columns(lines, ROUNDS_HEADING, ["Misread", "Polish"], col(R.cols, "rounds", "task")):
            done.append("Feedback rounds: Misread and Polish columns (old totals kept under Rounds)")
    for h in (MAGNITUDE_HEADING, EXEMPLARS_HEADING, ROUNDS_HEADING, RETIRED_HEADING):
        if ensure_section(lines, h):
            done.append(h.lstrip("# ") + " table")
    return done


def opt_col(cols, *names):
    low = [c.lower() for c in cols]
    return next((low.index(n.lower()) for n in names if n.lower() in low), None)


def by_name(cols, **vals):
    """A row for this table's columns, filled by (case-insensitive) column name."""
    low = [c.lower() for c in cols]
    row = [""] * len(cols)
    for k, v in vals.items():
        k = k.replace("_", " ").lower()
        if k in low:
            row[low.index(k)] = "" if v is None else str(v)
    return row


def next_number(lines, P):
    nums = [int(r[0]) for r in P.rows() if r[0].isdigit()]
    if has_heading(lines, RETIRED_HEADING):
        nums += [int(r[0]) for r in Table(lines, RETIRED_HEADING).rows() if r[0].isdigit()]
    return max(nums + [0]) + 1


def to_int(v, name, allow_zero=True):
    try:
        n = int(v)
        assert n >= (0 if allow_zero else 1)
        return n
    except (TypeError, ValueError, AssertionError):
        sys.exit(f"lexicon: --{name} must be a whole number")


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
    ap.add_argument("cmd", choices=["where", "init", "find", "list", "add", "bump", "contradict", "edit", "retire", "word",
                                    "ambiguous", "calibrate", "exemplar", "rounds", "promote", "migrate"])
    ap.add_argument("args", nargs="*")
    ap.add_argument("--file", type=Path, help="lexicon.md to use (default: <data folder>/lexicon.md)")
    for a in ("says", "means", "context", "evidence", "conf", "note", "term", "effect", "min-conf", "phrase", "meanings",
              "seen", "task", "n", "why", "not", "misread", "polish", "path", "what"):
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
    writing = (o.cmd in ("add", "bump", "contradict", "edit", "retire", "word", "ambiguous", "calibrate", "migrate")
               or (o.cmd == "rounds" and o.task) or (o.cmd == "exemplar" and o.path))
    changed = migrate(lines) if writing else []         # reading never writes, so it never migrates either
    if o.cmd == "migrate":
        if changed:
            save(o.file, lines)
        print("migrated: " + "; ".join(changed) if changed else "already up to date")
        return
    P = Table(lines, "## Phrases")
    C_SAYS = col(P.cols, "you say", suffix=" says")
    C_MEANS = col(P.cols, "means (technical terms)", "means")
    C_CTX, C_EV, C_CNT, C_CONF, C_LAST = (col(P.cols, k) for k in ("context", "evidence", "count", "conf", "last"))
    C_WHY, C_NOT = opt_col(P.cols, WHY), opt_col(P.cols, NOT, "not")

    def ctx_ok(r):
        return not o.context or r[C_CTX] in (o.context, "any") or o.context == "any"

    def ctx_ok_cols(T, r):
        c = opt_col(T.cols, "context")
        return c is None or not o.context or o.context == "any" or r[c] in (o.context, "any", "")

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
        mag = []
        if has_heading(lines, MAGNITUDE_HEADING):
            M = Table(lines, MAGNITUDE_HEADING)
            phrase = norm(" ".join(o.args))
            mag = [r for r in M.rows() if ctx_ok_cols(M, r) and norm(r[0].strip('"')) and norm(r[0].strip('"')) in phrase]
            if mag:
                print("\nMAGNITUDE (what this size word meant before):")
                show(M.cols, mag)
        if not hits and not amb and not mag:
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
        n = next_number(lines, P)
        row = [""] * len(P.cols)
        row[0], row[C_SAYS], row[C_MEANS], row[C_CTX] = str(n), f'"{says}"', o.means, o.context
        row[C_EV], row[C_CNT], row[C_CONF], row[C_LAST] = o.evidence, "0" if conf == "LOW" else "1", conf, TODAY
        row[C_WHY], row[C_NOT] = o.why or "", getattr(o, "not") or ""
        P.append(row)
        save(o.file, lines)
        print(f"added #{n}")
        return

    if o.cmd in ("bump", "contradict", "edit", "retire"):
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
            if o.why:                                   # a why given on confirmation replaces an inferred one
                r[C_WHY] = o.why
            if getattr(o, "not"):
                parts = [p.strip() for p in r[C_NOT].split(" · ") if p.strip()]
                if norm(getattr(o, "not")) not in [norm(p) for p in parts]:
                    r[C_NOT] = " · ".join(parts + [getattr(o, "not")])
        elif o.cmd == "edit":
            fields = {"says": C_SAYS, "means": C_MEANS, "why": C_WHY, "not": C_NOT, "context": C_CTX}
            given = {k: getattr(o, k) for k in fields if getattr(o, k)}
            if not given:
                sys.exit("lexicon edit: give at least one of --says --means --why --not --context")
            for name, v in given.items():
                r[fields[name]] = f'"{v.strip().strip(chr(34) + "“”")}"' if name == "says" else v
        elif o.cmd == "retire":
            if not o.note:
                sys.exit("lexicon retire: --note is required (why it leaves, and where it went)")
            RT = Table(lines, RETIRED_HEADING)
            RT.append(by_name(RT.cols, **{"#": r[0], "you say": r[C_SAYS], "means (technical terms)": r[C_MEANS],
                                          "context": r[C_CTX], "note": o.note, "retired": TODAY}))
            P = Table(lines, "## Phrases")
            P.remove(k)
            save(o.file, lines)
            print(f"retired #{r[0]} (kept under Retired; its number is not reused)")
            return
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

    if o.cmd == "calibrate":
        for k in ("phrase", "means", "context", "evidence"):
            if not getattr(o, k):
                sys.exit(f"lexicon calibrate: --{k} is required")
        M = Table(lines, MAGNITUDE_HEADING)
        word = o.phrase.strip().strip('"“”')
        for k, r in enumerate(M.rows()):
            if norm(r[0].strip('"')) == norm(word) and r[2] == o.context:
                parts = [p.strip() for p in r[1].split(";") if p.strip()] + [o.means]
                ev = [p.strip() for p in r[3].split(";") if p.strip()] + [o.evidence]
                r[1], r[3] = "; ".join(parts[-3:]), "; ".join(ev[-3:])
                r[4], r[5] = str(int(r[4] or 0) + 1), TODAY
                M.set_row(k, r)
                save(o.file, lines)
                print(f'updated "{word}" ({o.context}): {r[1]}')
                return
        M.append([f'"{word}"', o.means, o.context, o.evidence, "1", TODAY])
        save(o.file, lines)
        print(f'added magnitude word "{word}"')
        return

    if o.cmd == "exemplar":
        if not o.path:
            if not has_heading(lines, EXEMPLARS_HEADING):
                print("no exemplars yet")
                return
            E = Table(lines, EXEMPLARS_HEADING)
            rows = [r for r in E.rows() if ctx_ok_cols(E, r)]
            show(E.cols, rows) if rows else print("no exemplars yet")
            return
        if not o.what or not o.context:
            sys.exit("lexicon exemplar: --path, --what and --context are required to add one")
        E = Table(lines, EXEMPLARS_HEADING)
        n = max([int(r[0]) for r in E.rows() if r[0].isdigit()] + [0]) + 1
        E.append([str(n), o.path, o.what, o.context, TODAY])
        save(o.file, lines)
        print(f"added exemplar #{n}")
        return

    if o.cmd == "rounds":
        if o.task:
            if o.n is not None:
                sys.exit("lexicon rounds: use --misread N --polish N (misread = Claude got the meaning wrong)")
            if o.misread is None and o.polish is None:
                sys.exit("lexicon rounds: give --misread N and --polish N")
            mis, pol = to_int(o.misread or 0, "misread"), to_int(o.polish or 0, "polish")
            R = Table(lines, ROUNDS_HEADING)
            R.append(by_name(R.cols, date=TODAY, task=o.task, misread=mis, polish=pol, rounds=mis + pol, context=o.context or ""))
            save(o.file, lines)
            print(f"logged: {o.task} = {mis} misread, {pol} polish")
            return
        if not has_heading(lines, ROUNDS_HEADING):
            print("no feedback rounds logged yet")
            return
        R = Table(lines, ROUNDS_HEADING)
        c_d, c_m, c_p, c_r = (opt_col(R.cols, k) for k in ("date", "misread", "polish", "rounds"))
        weeks = {}
        for r in R.rows():
            try:
                d = datetime.date.fromisoformat(r[c_d])
            except (ValueError, TypeError):
                continue
            num = lambda c: int(r[c]) if c is not None and r[c].strip().isdigit() else None
            mis, pol, tot = num(c_m), num(c_p), num(c_r)
            if tot is None and (mis is not None or pol is not None):
                tot = (mis or 0) + (pol or 0)
            if tot is None:
                continue
            y, w, _ = d.isocalendar()
            weeks.setdefault(f"{y}-W{w:02d}", []).append((mis, tot))
        if not weeks:
            print("no feedback rounds logged yet")
            return
        for wk in sorted(weeks)[-8:]:
            v = weeks[wk]
            known = [m for m, _ in v if m is not None]
            mis = f"{sum(known) / len(known):.1f} misread" if known else "misread not logged"
            print(f"{wk}: {mis} · {sum(t for _, t in v) / len(v):.1f} rounds in all, on average over "
                  f"{len(v)} task{'s' if len(v) != 1 else ''}")
        return

    if o.cmd == "promote":
        profile = o.file.parent / "taste-profile.md"
        promoted = set(re.findall(r"lexicon #(\d+)", profile.read_text(encoding="utf-8"))) if profile.exists() else set()
        ready = [r for r in P.rows() if r[C_CONF] == "HIGH" and (r[C_CNT] or "0").isdigit() and int(r[C_CNT]) >= 3
                 and r[0] not in promoted]
        flagged = [r for r in P.rows() if "CONTRADICTED" in r[C_EV]]
        print(f"READY FOR THE TASTE PROFILE ({len(ready)}): count ≥ 3, HIGH, not yet cited as 'lexicon #N' in {profile.name}")
        show(P.cols, ready)
        nowhy = [r[0] for r in ready if C_WHY is None or not r[C_WHY].strip() or r[C_WHY].strip().lower().startswith("inferred")]
        if nowhy:
            print(f"NEEDS A CONFIRMED WHY before promotion: #{', #'.join(nowhy)} (ask the user, then bump N --why \"...\")")
        print(f"\nCONTRADICTED ({len(flagged)}): ask which meaning holds now")
        show(P.cols, flagged)
        return


if __name__ == "__main__":
    main()
