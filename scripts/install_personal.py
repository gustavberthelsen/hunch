#!/usr/bin/env python3
"""Install Hunch as personal Claude Code skills, for machines where plugin marketplaces are blocked.

  python3 scripts/install_personal.py              install (or update) into ~/.claude
  python3 scripts/install_personal.py --dry-run    show what would happen, change nothing
  python3 scripts/install_personal.py --uninstall  remove what this script installed
  python3 scripts/install_personal.py --force      overwrite a folder or file this script didn't create

What it writes (macOS, Windows and Linux; Python 3.8+, standard library only):
  <claude dir>/skills/hunch/            the skill
  <claude dir>/skills/hunch-review/     the periodic review skill
  <claude dir>/commands/hunch-deconstruct.md, hunch-compare.md   (the plugin's /hunch:deconstruct and
                                        /hunch:compare, renamed so they can't collide with other /compare commands)

<claude dir> is ~/.claude, or $CLAUDE_CONFIG_DIR, or --claude-dir. To update: git pull, run this again.
Each installed skill folder gets a small marker file, so a later run knows the folder is its own.
"""
import argparse, json, os, shutil, sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SKILLS = ["hunch", "hunch-review"]
COMMANDS = {"deconstruct.md": "hunch-deconstruct.md", "compare.md": "hunch-compare.md"}
MARKER = ".installed-by-hunch"
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store")


def version():
    try:
        return json.loads((REPO / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
    except Exception:
        return "unknown"


def read_marker(folder):
    try:
        return json.loads((folder / MARKER).read_text(encoding="utf-8"))
    except Exception:
        return None


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    ap = argparse.ArgumentParser(description="Install Hunch as personal Claude Code skills.")
    ap.add_argument("--claude-dir", help="Claude Code config folder (default: $CLAUDE_CONFIG_DIR or ~/.claude)")
    ap.add_argument("--uninstall", action="store_true", help="remove what this script installed")
    ap.add_argument("--dry-run", action="store_true", help="show what would happen, change nothing")
    ap.add_argument("--force", action="store_true", help="overwrite folders or files this script didn't create")
    a = ap.parse_args(argv)

    claude = Path(a.claude_dir or os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    skills_dir, commands_dir = claude / "skills", claude / "commands"
    say = (lambda m: print(("[dry run] " if a.dry_run else "") + m))
    problems = 0
    # Commands we wrote earlier are listed in the hunch skill's marker: read it before anything is removed.
    owned = set((read_marker(skills_dir / "hunch") or {}).get("commands", []))

    for name in SKILLS:
        src, dst = REPO / "skills" / name, skills_dir / name
        if not (src / "SKILL.md").is_file():
            print(f"Can't find {src / 'SKILL.md'}: run this from a full copy of the Hunch repo.", file=sys.stderr)
            return 1
        mine = read_marker(dst) is not None
        if a.uninstall:
            if not dst.exists():
                say(f"skip   {dst} (not installed)")
            elif not mine and not a.force:
                print(f"keep   {dst}: not installed by this script (use --force to remove it)", file=sys.stderr)
                problems += 1
            else:
                say(f"remove {dst}")
                if not a.dry_run:
                    shutil.rmtree(dst)
            continue
        if dst.exists() and not mine and not a.force:
            print(f"STOP   {dst} already exists and wasn't installed by this script.\n"
                  f"       Move it away, or run again with --force to replace it.", file=sys.stderr)
            problems += 1
            continue
        say(f"{'update' if dst.exists() else 'install'} {dst}")
        if not a.dry_run:
            if dst.exists():
                shutil.rmtree(dst)
            shutil.copytree(src, dst, ignore=IGNORE)
            (dst / MARKER).write_text(json.dumps({"version": version(), "source": str(REPO)}) + "\n", encoding="utf-8")

    # Commands: we only ever touch files listed in `owned`, unless --force.
    written = []
    for src_name, dst_name in COMMANDS.items():
        src, dst = REPO / "commands" / src_name, commands_dir / dst_name
        if a.uninstall:
            if dst.exists() and (dst_name in owned or a.force):
                say(f"remove {dst}")
                if not a.dry_run:
                    dst.unlink()
            elif dst.exists():
                print(f"keep   {dst}: not installed by this script (use --force to remove it)", file=sys.stderr)
                problems += 1
            continue
        if problems:
            continue
        if dst.exists() and dst_name not in owned and not a.force:
            print(f"STOP   {dst} already exists and wasn't installed by this script (use --force to replace it).", file=sys.stderr)
            problems += 1
            continue
        say(f"{'update' if dst.exists() else 'install'} {dst}")
        if not a.dry_run:
            commands_dir.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
        written.append(dst_name)

    if not a.uninstall and written and not a.dry_run and not problems:
        m = read_marker(skills_dir / "hunch") or {}
        m["commands"] = written
        (skills_dir / "hunch" / MARKER).write_text(json.dumps(m) + "\n", encoding="utf-8")

    if problems:
        print("\nSome items were skipped (see above). Fix those and run again.", file=sys.stderr)
        return 1
    if a.dry_run:
        return 0
    if a.uninstall:
        print("\nHunch personal install removed. Your data folder (the Visual Lexicon) was not touched.")
    else:
        print(f"\nHunch {version()} installed. Restart Claude Code (or start a new chat), then try:\n"
              "  /hunch-deconstruct <image>    /hunch-compare    /hunch-review (skill)\n"
              "Your data folder is ~/.hunch/ unless HUNCH_DIR is set.\n"
              "Pages open and save in the Sticky VS Code extension: https://github.com/gustavberthelsen/sticky/releases/latest")
    return 0


if __name__ == "__main__":
    sys.exit(main())
