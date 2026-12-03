#!/usr/bin/env python3
"""Comparison picture and fly-through for one 3D try.
  SPLAT_DIR=projects/NAME/3d python3 tools/splat/compare.py NAME [--upright] [--side 5] [--sway 2 --turn 8] [--novideo]
Row 1: real frames. Row 2: the copy from the same camera spots. Row 3: the copy moved aside (SIDE steps), up 1 step, turned 20 degrees.
Writes splat/out/NAME/compare.jpg, view_*.jpg and fly_NAME.mp4."""
import json, os, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(os.environ.get("SPLAT_DIR") or sys.exit("Set SPLAT_DIR to the project's 3d folder, e.g. projects/NAME/3d")).resolve()
VIEWER = Path(__file__).resolve().parent / 'viewer'
a = sys.argv[1:]
name = a[0]
upright = '--upright' in a
side = float(a[a.index('--side') + 1]) if '--side' in a else 5
sway = a[a.index('--sway') + 1] if '--sway' in a else '2'      # fly-through: how far it swings sideways (steps) and turns (degrees)
turn = a[a.index('--turn') + 1] if '--turn' in a else '8'
D = ROOT / 'frames' / name / 'undist'
poses = json.loads((D / 'poses.json').read_text())
n = len(poses)
idx = [round(f * (n - 1)) for f in (0.1, 0.37, 0.63, 0.9)]
views = [str(i) for i in idx] + [f'{i},{side if k % 2 == 0 else -side},1,0,{20 if k % 2 == 0 else -20}' for k, i in enumerate(idx)]
W, H = (720, 1280) if upright else (1280, 720)
plys = sorted((ROOT / 'out' / name).glob(f'{name}_*.ply'), key=lambda p: int(p.stem.rsplit('_', 1)[-1]) if p.stem.rsplit('_', 1)[-1].isdigit() else -1)
if not plys:
    sys.exit(f'No 3D copy found in out/{name}/ (expected {name}_<steps>.ply)')
ply = str(plys[-1].relative_to(ROOT))   # the longest-trained copy (STEPS=7000 quick, 15000 full)
cmd = ['node', str(VIEWER / 'shots.mjs'), '--ply', ply, '--poses', f'frames/{name}/undist/poses.json', '--out', f'out/{name}/view',
       '--views', ';'.join(views), '--width', str(W), '--height', str(H)]
subprocess.run(cmd, cwd=ROOT, check=True)
tw, th = (270, 480) if upright else (480, 270)
lab = 30
sheet = Image.new('RGB', (4 * tw, 3 * (th + lab)), (20, 20, 20))
d = ImageDraw.Draw(sheet)
font = ImageFont.load_default(size=20)
rows = ['Real frames from the video', 'The 3D copy, from the same camera spots',
        f'The 3D copy, moved {side:g} steps aside, 1 up, turned 20 degrees']
for r in range(3):
    d.text((8, r * (th + lab) + 5), rows[r], fill='yellow', font=font)
    for c in range(4):
        if r == 0:
            im = Image.open(D / 'images' / poses[idx[c]]['name'])
        else:
            im = Image.open(ROOT / 'out' / name / f'view_{(r - 1) * 4 + c + 1}.jpg')
        sheet.paste(im.convert('RGB').resize((tw, th)), (c * tw, r * (th + lab) + lab))
sheet.save(ROOT / 'out' / name / 'compare.jpg', quality=88)
print('compare:', ROOT / 'out' / name / 'compare.jpg', 'frames used', idx, 'of', n)
if '--novideo' not in a:
    subprocess.run(['node', str(VIEWER / 'shots.mjs'), '--ply', ply, '--poses', f'frames/{name}/undist/poses.json', '--video',
                    f'out/{name}/fly_{name}.mp4', '--seconds', '16', '--sway', sway, '--turn', turn, '--width', str(W), '--height', str(H)],
                   cwd=ROOT, check=True)
