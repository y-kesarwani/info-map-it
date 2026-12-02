#!/usr/bin/env python3
"""Write masks that hide one fixed box (a channel logo) for every picture of a dataset:
    python3 tools/splat/boxmask.py DATASET_DIR x0,y0,x1,y1      (fractions of the picture; black = ignore)"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw
root = Path(sys.argv[1]); boxes = [[float(v) for v in b.split(",")] for b in sys.argv[2].split(";")]
(root / "masks").mkdir(exist_ok=True)
n = 0
for f in sorted((root / "images").iterdir()):
    w, h = Image.open(f).size
    keep = Image.new("L", (w, h), 255)
    for x0, y0, x1, y1 in boxes:
        ImageDraw.Draw(keep).rectangle([int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h)], fill=0)
    keep.save(root / "masks" / (f.stem + ".png")); n += 1
print(n, "masks written")
