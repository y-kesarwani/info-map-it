#!/usr/bin/env python3
"""Cut frames from a video into a dataset folder for the 3D work, with masks for things drawn on top of the video.

    tools/splat/venv/bin/python tools/splat/prep.py VIDEO DATASET_DIR --start 98 --seconds 22 --fps 5 [--width 1280] [--maskbox x0,y0,x1,y1]

Writes DATASET_DIR/images/f_0001.jpg ... and, with --maskbox, masks that hide logos and captions:
masks/f_0001.png (for Brush) and masks_colmap/f_0001.jpg.png (for COLMAP). White = use, black = ignore.
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

a = sys.argv[1:]
opt = lambda k, d=None: a[a.index("--" + k) + 1] if "--" + k in a else d
video, root = Path(a[0]), Path(a[1])
images = root / "images"
images.mkdir(parents=True, exist_ok=True)
for old in images.glob("*.jpg"):
    old.unlink()
width = int(opt("width", 1280))
subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(opt("start", 0)), "-t", str(opt("seconds", 20)), "-i", str(video),
                "-vf", f"fps={opt('fps', 3)},scale={width}:-2", "-q:v", "2", str(images / "f_%04d.jpg")], check=True)
files = sorted(images.glob("*.jpg"))
print(len(files), "frames")
if opt("maskbox"):            # hide one fixed box, e.g. a channel logo:  --maskbox 0.82,0,1,0.2  (fractions of the picture)
    boxes = [[float(v) for v in b.split(",")] for b in opt("maskbox").split(";")]      # several boxes: "x0,y0,x1,y1;x0,y0,x1,y1"
    for d in ("masks", "masks_colmap"):
        (root / d).mkdir(exist_ok=True)
    for f in files:
        w, h = Image.open(f).size
        keep = Image.new("L", (w, h), 255)
        for x0, y0, x1, y1 in boxes:
            ImageDraw.Draw(keep).rectangle([int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h)], fill=0)
        keep.save(root / "masks" / (f.stem + ".png"))
        keep.save(root / "masks_colmap" / (f.name + ".png"))
    print("box masks written")
