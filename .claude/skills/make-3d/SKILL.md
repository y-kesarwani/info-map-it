---
name: make-3d
description: EXPERIMENTAL (version 2). Build a 3D copy (Gaussian splat) of one place from a slow video, on this laptop. Use only when the user asks for 3D, "3D copy", "splat", or "walk around the place".
---

# Make a 3D copy (experimental)

Read `docs/3d_recipe.md` first. Tell the user this is experimental and slow (about 30 to 60
minutes per place) and uses the GPU. One build at a time. Ask before starting.

**Only from the team's own videos or free-licence footage.** Never from Street View, Apple
Look Around or other people's photos.

1. Setup (first time): `python3 tools/doctor.py --3d`. It says how to get the 3D venv
   (pycolmap), Brush, and the viewer packages. Nothing large is in this repo.
2. Pick a short part of one video (20 to 60 seconds). Best: a slow half circle around the
   place, the place kept in the middle of the picture, even light.
3. Note boxes to hide (logos, captions) as parts of the picture: `x0,y0,x1,y1`, e.g. `0.8,0,1,0.15`.
4. Run (one at a time, in the background):
   `SPLAT_DIR=$PWD/projects/NAME/3d tools/splat/build_one.sh TRY /full/path/video.mp4 START SECONDS FPS "BOXES"`
   For walks add `MAPPER=global`. It stops early if fewer than half the frames are placed.
5. Compare: `SPLAT_DIR=$PWD/projects/NAME/3d python3 tools/splat/compare.py TRY`
   (real frames / copy from the same spots / copy moved aside).
6. Look around: `SPLAT_DIR=$PWD/projects/NAME/3d node tools/splat/viewer/serve.mjs`, open
   http://127.0.0.1:8765/ (the user opens it; you do not).
7. Write one row per try in `projects/NAME/3d/NOTES.md`: place, source, frames, placed, result.
