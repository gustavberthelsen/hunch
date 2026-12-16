#!/usr/bin/env python3
"""Open a Hunch page (compare page, reference card, glossary) in a Sticky tab in VS Code, so it can save.

  open_page.py "<abs path>/<name>.compare.html"     [--print]  only print the link, don't open it

Uses Sticky's open link (Sticky 0.3.0+): vscode://gustavberthelsen.sticky/open?b64=<base64url path>.
VS Code shows the tab in its most recently focused window. Sticky only opens files inside a folder that is
open in that window.

Exit codes: 0 = link sent to VS Code · 4 = Sticky missing or older than 0.3.0 (message says how to fix) ·
5 = no way to open a link here (tell the user: right-click the file in VS Code → Review with Claude).
"""
import argparse, base64, os, platform, re, shutil, subprocess, sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr):                      # UTF-8 output on every OS (Windows pipes default to cp1252)
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

EXT_ID = "gustavberthelsen.sticky"
MIN = (0, 3, 0)
STICKY = "https://github.com/gustavberthelsen/sticky/releases/latest"


def link_for(path):
    b64 = base64.urlsafe_b64encode(str(path).encode("utf-8")).decode("ascii").rstrip("=")
    return f"vscode://{EXT_ID}/open?b64={b64}"


def find_code():
    """The VS Code command-line tool: on PATH, else the copy inside the macOS app bundle."""
    c = shutil.which("code")
    if c:
        return c
    for app in ("/Applications/Visual Studio Code.app", str(Path.home() / "Applications/Visual Studio Code.app")):
        c = Path(app) / "Contents/Resources/app/bin/code"
        if c.exists():
            return str(c)
    return None


def sticky_version(code):
    try:
        r = subprocess.run([code, "--list-extensions", "--show-versions"], capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return None
    m = re.search(re.escape(EXT_ID) + r"@(\d+)\.(\d+)\.(\d+)", r.stdout, re.I)
    return tuple(int(x) for x in m.groups()) if m else ()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", type=Path)
    ap.add_argument("--print", action="store_true", dest="only_print")
    o = ap.parse_args()
    f = o.file.expanduser().resolve()
    if not f.is_file() or f.suffix.lower() not in (".html", ".htm", ".pdf"):
        sys.exit(f"open_page: not an .html/.pdf file: {f}")
    link = link_for(f)
    if o.only_print:
        print(link)
        return

    code = find_code()
    if code:
        v = sticky_version(code)
        if v == ():
            print(f"Sticky (VS Code extension) isn't installed. Install sticky-<version>.vsix from {STICKY}, "
                  "then run this again.")
            sys.exit(4)
        if v and v < MIN:
            print(f"Sticky {'.'.join(map(str, v))} is installed; Hunch needs 0.3.0 or later to open and save pages. "
                  f"Update from {STICKY}.")
            sys.exit(4)

    cwd = Path.cwd().resolve()
    if cwd != f and cwd not in f.parents:
        print(f"note: {f} is outside the current folder ({cwd}). Sticky only opens files inside a folder that is "
              "open in VS Code.")

    system = platform.system()
    if code:
        cmd = [code, "--open-url", link]
    elif system == "Darwin":
        cmd = ["open", link]
    elif system == "Windows":
        cmd = ["cmd", "/c", "start", "", link]
    elif shutil.which("xdg-open"):
        cmd = ["xdg-open", link]
    else:
        print(f"Can't open links from here. Ask the user to right-click {f.name} in VS Code → Review with Claude.")
        sys.exit(5)
    try:
        subprocess.run(cmd, check=True, capture_output=True, timeout=20)
    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
        print(f"Couldn't open the link ({e}). Ask the user to right-click {f.name} in VS Code → Review with Claude.")
        sys.exit(5)
    print(f"Opened in Sticky: {f}")
    print("If no tab appeared, right-click the file in VS Code's Explorer → Review with Claude.")


if __name__ == "__main__":
    main()
