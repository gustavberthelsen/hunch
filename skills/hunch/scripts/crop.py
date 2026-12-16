#!/usr/bin/env python3
"""Crop a region of an image (box as fractions), so Claude can look at it closely.

  crop.py --image ref.jpg --box 0.55,0.2,0.2,0.3 [--pad 0.02] [--out crop.png]
  crop.py --image ref.jpg --size          print width x height in px

Uses Pillow if it is installed, else macOS `sips`. With neither, exits with code 3 and prints how to
install Pillow (cropping is optional: Claude can still read the whole image).
Without --out the crop goes to the system temp folder (printed). Never edits the source image.
"""
import argparse, shutil, subprocess, sys, tempfile
from pathlib import Path

for _s in (sys.stdout, sys.stderr):                      # UTF-8 output on every OS (Windows pipes default to cp1252)
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

try:
    from PIL import Image
except ImportError:
    Image = None

HINT = "crop: needs Pillow (python3 -m pip install pillow) or macOS sips. Continue with the whole image."


def size(img):
    if Image:
        with Image.open(img) as im:
            return im.size
    r = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", str(img)], capture_output=True, text=True)
    vals = {}
    for line in r.stdout.splitlines():
        if ":" in line and "pixel" in line:
            k, v = line.split(":")
            vals[k.strip()] = int(v)
    if len(vals) != 2:
        sys.exit("crop: could not read the image size\n" + r.stderr)
    return vals["pixelWidth"], vals["pixelHeight"]


def crop(img, px, py, pw, ph, out):
    if Image:
        with Image.open(img) as im:
            im.crop((px, py, px + pw, py + ph)).save(out, "PNG")
        return
    r = subprocess.run(["sips", "-s", "format", "png", "-c", str(ph), str(pw), "--cropOffset", str(py), str(px),
                        str(img), "--out", str(out)], capture_output=True, text=True)
    if r.returncode != 0 or not out.exists():
        sys.exit("crop: sips failed\n" + r.stderr)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--image", required=True, type=Path)
    ap.add_argument("--box")
    ap.add_argument("--pad", type=float, default=0.0)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--size", action="store_true")
    o = ap.parse_args()
    if not Image and not shutil.which("sips"):
        print(HINT, file=sys.stderr)
        sys.exit(3)
    if not o.image.exists():
        sys.exit(f"crop: no such image: {o.image}")
    W, H = size(o.image)
    if o.size:
        print(f"{W}x{H}")
        return
    if not o.box:
        sys.exit("crop: --box x,y,w,h is required")
    try:
        x, y, w, h = (float(v) for v in o.box.split(","))
    except ValueError:
        sys.exit("crop: --box is four fractions: x,y,w,h")
    x, y = max(0.0, x - o.pad), max(0.0, y - o.pad)
    w, h = min(1 - x, w + 2 * o.pad), min(1 - y, h + 2 * o.pad)
    px, py, pw, ph = round(x * W), round(y * H), max(1, round(w * W)), max(1, round(h * H))
    out = o.out or Path(tempfile.gettempdir()) / f"crop-{o.image.stem}-{px}-{py}-{pw}x{ph}.png"
    crop(o.image, px, py, pw, ph, out)
    print(out)


if __name__ == "__main__":
    main()
