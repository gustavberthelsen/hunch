"""Tests for the Hunch skill scripts: python -m unittest discover test"""
import json, os, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REPO / "skills" / "hunch" / "scripts"
EXAMPLES = REPO / "examples"


def run(script, *args, env=None, cwd=None):
    e = dict(os.environ, **(env or {}))
    return subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, args)], capture_output=True, text=True,
                          encoding="utf-8", env=e, cwd=cwd)


class Tmp(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="hunch æ "))
        self.env = {"HUNCH_DIR": str(self.tmp / "data")}

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def lex(self, *args, ok=True):
        r = run("lexicon.py", *args, env=self.env)
        if ok:
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r


class LexiconTest(Tmp):
    def test_where_and_init(self):
        self.assertEqual(self.lex("where").stdout.strip(), str(self.tmp / "data"))
        self.assertFalse((self.tmp / "data").exists(), "where must not create anything")
        r = self.lex("init")
        self.assertIn("created lexicon.md, taste-profile.md, glossary.html", r.stdout)
        for f in ("lexicon.md", "taste-profile.md", "glossary.html", "crops"):
            self.assertTrue((self.tmp / "data" / f).exists(), f)
        (self.tmp / "data" / "lexicon.md").write_text((self.tmp / "data" / "lexicon.md").read_text() + "\nmine\n")
        self.assertIn("already set up", self.lex("init").stdout)
        self.assertTrue((self.tmp / "data" / "lexicon.md").read_text().endswith("\nmine\n"), "init never overwrites")

    def test_default_folder_is_home_dot_hunch(self):
        env = dict(os.environ, HOME=str(self.tmp), USERPROFILE=str(self.tmp))
        env.pop("HUNCH_DIR", None)
        r = subprocess.run([sys.executable, str(SCRIPTS / "lexicon.py"), "where"], capture_output=True, text=True, encoding="utf-8", env=env)
        self.assertEqual(Path(r.stdout.strip()), self.tmp / ".hunch")

    def test_find_creates_folder_on_first_use(self):
        self.assertIn("no match", self.lex("find", "flat").stdout)
        self.assertTrue((self.tmp / "data" / "lexicon.md").exists())

    def test_add_bump_to_high_and_find(self):
        self.assertIn("added #1", self.lex("add", "--says", "looks flat", "--means", "missing depth cues: rim light",
                                           "--context", "3d", "--evidence", "hero.html").stdout)
        self.assertIn("added #2", self.lex("add", "--says", "too busy", "--means", "too many accents", "--context", "web",
                                           "--evidence", "x", "--conf", "LOW").stdout)
        dup = self.lex("add", "--says", "Looks flat!", "--means", "y", "--context", "3d", "--evidence", "z", ok=False)
        self.assertEqual(dup.returncode, 2)
        self.assertIn("exists as row #1", dup.stdout)
        self.lex("bump", "1", "--evidence", "b1")
        out = self.lex("bump", "1", "--evidence", "b2").stdout
        self.assertIn("Count: 3", out)
        self.assertIn("Conf: HIGH", out)
        self.assertIn("/hunch-review", out)
        self.assertIn("Evidence: hero.html; b1; b2", out)
        found = self.lex("find", "rim", "--context", "3d").stdout
        self.assertIn('"looks flat"', found)
        self.assertNotIn("too busy", found)
        self.assertNotIn("looks flat", self.lex("find", "flat", "--context", "web").stdout)
        self.assertIn("Conf: LOW", self.lex("list", "--context", "web").stdout)
        self.assertNotIn("too busy", self.lex("list", "--min-conf", "MED").stdout)

    def test_contradict_word_ambiguous_promote(self):
        for i, says in enumerate(("flat", "premium"), 1):
            self.lex("add", "--says", says, "--means", "m" + str(i), "--context", "web", "--evidence", "e")
        self.lex("bump", "1"); self.lex("bump", "1")
        self.assertIn("flagged LOW", self.lex("contradict", "2", "--note", "meant spacing").stdout)
        self.assertIn("added word #1", self.lex("word", "--term", "hairline", "--effect", "precise", "--context", "web",
                                                "--evidence", "e").stdout)
        self.assertEqual(self.lex("word", "--term", "Hairline", "--effect", "x", "--context", "web", "--evidence", "e",
                                  ok=False).returncode, 1)
        self.lex("ambiguous", "--phrase", "off", "--meanings", "(a) spacing · (b) colour")
        self.assertIn("AMBIGUOUS", self.lex("find", "off").stdout)
        p = self.lex("promote").stdout
        self.assertIn("READY FOR THE TASTE PROFILE (1)", p)
        self.assertIn("CONTRADICTED (1)", p)
        prof = self.tmp / "data" / "taste-profile.md"
        prof.write_text(prof.read_text() + "\n| Keep | x | web | stable | lexicon #1 |\n")
        self.assertIn("READY FOR THE TASTE PROFILE (0)", self.lex("promote").stdout)

    def test_rounds_and_old_lexicons_without_the_table(self):
        self.assertIn("no feedback rounds", self.lex("rounds").stdout)
        self.lex("rounds", "--task", "hero", "--n", "3", "--context", "3d")
        self.lex("rounds", "--task", "card", "--n", "1")
        self.assertIn("2.0 rounds on average over 2 tasks", self.lex("rounds").stdout)
        self.assertEqual(self.lex("rounds", "--task", "x", "--n", "zero", ok=False).returncode, 1)
        # a lexicon from before the "Feedback rounds" table, with a personal column name: both still work
        old = self.tmp / "old.md"
        old.write_text("# Mine\n\nIntro kept as is.\n\n## Phrases\n\n| # | Alex says | Means (technical terms) | Context | Evidence | Count | Conf | Last |\n"
                       "|---|---|---|---|---|---|---|---|\n| 1 | \"flat\" | no depth | 3d | e | 1 | MED | 2026-01-01 |\n\n"
                       "## Words that worked\n\n| # | Term | Effect | Context | Evidence |\n|---|---|---|---|---|\n\n"
                       "## Ambiguous phrases\n\n| Phrase | Competing meanings | Seen |\n|---|---|---|\n", encoding="utf-8")
        before = old.read_bytes()
        r = run("lexicon.py", "find", "flat", "--file", old)
        self.assertIn("Alex says: \"flat\"", r.stdout)
        run("lexicon.py", "rounds", "--file", old)
        self.assertEqual(old.read_bytes(), before, "reading never writes")
        r = run("lexicon.py", "rounds", "--task", "t", "--n", "2", "--file", old)
        self.assertEqual(r.returncode, 0, r.stderr)
        text = old.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("# Mine\n\nIntro kept as is.\n"))
        self.assertIn("## Feedback rounds", text)
        self.assertIn("| t | 2 |", text)
        self.assertNotIn("\r", text)


class MakePageTest(Tmp):
    def build(self, kind, cfg, out_name):
        shutil.copy(EXAMPLES / "plan-card.html", self.tmp)
        shutil.copy(EXAMPLES / "poster.png", self.tmp)
        c = self.tmp / "cfg.json"
        c.write_text(json.dumps(cfg), encoding="utf-8")
        return run("make_page.py", kind, "--config", c, "--out", self.tmp / out_name)

    def example(self, name):
        return json.loads((EXAMPLES / name).read_text(encoding="utf-8"))

    def test_examples_build_and_inline_config_safely(self):
        cfg = self.example("plan-card.compare.json")
        cfg["said"] = "</script><b>x"
        r = self.build("compare", cfg, "p.compare.html")
        self.assertEqual(r.returncode, 0, r.stderr)
        page = (self.tmp / "p.compare.html").read_text(encoding="utf-8")
        self.assertIn('<script id="config" type="application/json">{', page)
        self.assertNotIn("/*__DELIVER__*/", page)
        self.assertIn("window.VT", page)
        self.assertIn("<\\/script><b>x", page)
        self.assertEqual(self.build("reference", self.example("poster.reference.json"), "p.reference.html").returncode, 0)

    def test_validation(self):
        cmp = self.example("plan-card.compare.json")
        bad = [
            ("compare", dict(cmp, variants=cmp["variants"][:1]), "2–6 variants"),
            ("compare", dict(cmp, source="missing.html"), "source not found"),
            ("compare", dict(cmp, variants=[dict(v, id="A") for v in cmp["variants"]]), "unique 'id'"),
            ("compare", dict(cmp, controls=[{"path": "--x", "term": "X", "min": 1, "max": 1}]), "min must be below max"),
            ("compare", dict(cmp, hooks=["render"]), "hooks are"),
        ]
        ref = self.example("poster.reference.json")
        bad += [
            ("reference", dict(ref, image="nope.png"), "image not found"),
            ("reference", dict(ref, regions=[{"id": 1, "box": [0.8, 0.1, 0.5, 0.1]}]), "runs off the image"),
            ("reference", dict(ref, regions=[{"id": 1, "box": [0.1, 0.1, 2, 0.1]}]), "fractions"),
            ("reference", dict(ref, regions=[]), "unknown region"),
        ]
        for kind, cfg, msg in bad:
            r = self.build(kind, cfg, "x.html")
            self.assertNotEqual(r.returncode, 0, msg)
            self.assertIn(msg, r.stderr, msg)


class ResultTest(Tmp):
    def save(self, page, kind, data):
        d = self.tmp / ".review" / Path(page).stem
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{kind}.json").write_text(json.dumps({"version": 1, "kind": kind, "saved": "2026-12-16T10:00:00Z", "data": data}))
        return self.tmp / page

    def test_nothing_saved_yet(self):
        r = run("result.py", "--file", self.tmp / "a.compare.html")
        self.assertEqual(r.returncode, 3)
        self.assertIn("nothing saved yet", r.stdout)

    def test_choice(self):
        p = self.save("a.compare.html", "choice", {"picked": "B", "picked_term": "Elevation", "picked_plain": "floats",
                      "fine_tuned": {"--elevation": 0.7}, "said": "flat", "words": "it should lift off",
                      "odd_one_out": {"id": "C", "term": "Tonal contrast", "why": "too dark"}})
        out = run("result.py", "--file", p).stdout
        for s in ("PICKED: B = Elevation  (floats)", "FINE-TUNED: --elevation=0.7", "ODD ONE OUT: C (Tonal contrast) because: too dark",
                  "SAID BEFORE: flat", "THEIR WORDS: it should lift off"):
            self.assertIn(s, out)

    def test_brief_and_downloaded_file(self):
        data = {"keep": [{"dimension": "Typography", "term": "Tight tracking"}], "avoid": [{"dimension": "Surface", "term": "Drop shadow"}],
                "dont_care": [], "undecided": ["Grain"], "words": {"Typography": "big and tight"}, "overall": "calm",
                "points": [{"n": 1, "verdict": "keep", "box": [0.1, 0.1, 0.2, 0.2], "note": "this glow"}]}
        out = run("result.py", "--file", self.save("p.reference.html", "brief", data)).stdout
        for s in ("KEEP (1): Typography: Tight tracking", "AVOID (1): Surface: Drop shadow", "UNDECIDED (1): Grain",
                  "WORDS · Typography: big and tight", "OVERALL: calm", "POINT P1 keep"):
            self.assertIn(s, out)
        dl = self.tmp / "poster.brief.json"
        dl.write_text(json.dumps(dict(data, kind="brief")))
        self.assertIn("KEEP (1)", run("result.py", "--file", dl).stdout)


class CropAndOpenTest(Tmp):
    def test_crop_size_and_box(self):
        r = run("crop.py", "--image", EXAMPLES / "poster.png", "--size")
        if r.returncode == 3:
            self.skipTest("no Pillow or sips here")
        self.assertEqual(r.stdout.strip(), "1600x1000")
        out = self.tmp / "c.png"
        r = run("crop.py", "--image", EXAMPLES / "poster.png", "--box", "0.07,0.29,0.42,0.3", "--out", out)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(run("crop.py", "--image", out, "--size").stdout.strip(), "672x300")

    def test_open_link_round_trips(self):
        import base64
        page = self.tmp / "a b&c+%.html"
        page.write_text("<html></html>")
        link = run("open_page.py", page, "--print").stdout.strip()
        self.assertTrue(link.startswith("vscode://gustavberthelsen.sticky/open?b64="))
        b64 = link.split("b64=")[1]
        self.assertEqual(base64.urlsafe_b64decode(b64 + "=" * (-len(b64) % 4)).decode(), str(page.resolve()))
        self.assertNotEqual(run("open_page.py", self.tmp / "x.css", "--print").returncode, 0)


class InstallPersonalTest(Tmp):
    """scripts/install_personal.py: the install path for machines that block plugin marketplaces."""

    def install(self, *args):
        claude = self.tmp / "home" / ".claude"
        r = subprocess.run([sys.executable, str(REPO / "scripts" / "install_personal.py"), "--claude-dir", str(claude), *args],
                           capture_output=True, text=True, encoding="utf-8", env=dict(os.environ, PYTHONIOENCODING="utf-8"))
        return r, claude

    def test_install_update_uninstall(self):
        r, claude = self.install()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        for f in ("skills/hunch/SKILL.md", "skills/hunch/scripts/lexicon.py", "skills/hunch/templates/compare.html",
                  "skills/hunch-review/SKILL.md", "commands/hunch-deconstruct.md", "commands/hunch-compare.md"):
            self.assertTrue((claude / f).is_file(), f)
        self.assertFalse((claude / "commands" / "compare.md").exists(), "must not take the generic /compare name")
        # the installed copy runs from where it landed
        env = dict(os.environ, HUNCH_DIR=str(self.tmp / "data"))
        w = subprocess.run([sys.executable, str(claude / "skills/hunch/scripts/lexicon.py"), "where"], capture_output=True,
                           text=True, encoding="utf-8", env=env)
        self.assertEqual(w.stdout.strip(), str(self.tmp / "data"))
        # update: runs again, drops files that were removed from the repo
        (claude / "skills/hunch/stale.txt").write_text("x")
        r, _ = self.install()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertFalse((claude / "skills/hunch/stale.txt").exists())
        # uninstall removes everything it wrote and nothing else
        (claude / "commands" / "mine.md").write_text("keep me")
        r, _ = self.install("--uninstall")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(sorted(p.name for p in claude.rglob("*") if p.is_file()), ["mine.md"])

    def test_dry_run_changes_nothing(self):
        r, claude = self.install("--dry-run")
        self.assertEqual(r.returncode, 0)
        self.assertIn("install", r.stdout)
        self.assertFalse(claude.exists())

    def test_refuses_foreign_folder_and_file(self):
        r, claude = self.install("--dry-run")
        (claude / "skills" / "hunch").mkdir(parents=True)
        (claude / "skills" / "hunch" / "SKILL.md").write_text("someone else's")
        r, _ = self.install()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("already exists", r.stderr)
        self.assertEqual((claude / "skills" / "hunch" / "SKILL.md").read_text(), "someone else's")
        self.assertFalse((claude / "commands" / "hunch-compare.md").exists(), "nothing else is installed after a refusal")
        r, _ = self.install("--force")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("name: hunch", (claude / "skills" / "hunch" / "SKILL.md").read_text())

    def test_foreign_command_is_kept(self):
        r, claude = self.install()
        (claude / "commands" / "hunch-compare.md").write_text("mine")
        # a fresh install (marker lost) must not overwrite or delete a command it doesn't own
        (claude / "skills" / "hunch" / ".installed-by-hunch").write_text("{}")
        r, _ = self.install()
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual((claude / "commands" / "hunch-compare.md").read_text(), "mine")
        r, _ = self.install("--uninstall")
        self.assertEqual((claude / "commands" / "hunch-compare.md").read_text(), "mine")


if __name__ == "__main__":
    unittest.main()
