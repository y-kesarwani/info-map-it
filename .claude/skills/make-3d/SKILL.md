---
name: make-3d
description: Build a street 3D copy (Gaussian splat) of one key spot from a slow video, on this laptop, for the story video. Use when the start skill picks a 3D spot, or the user asks for 3D, "3D copy", "splat", or "walk around the place".
---

# Make a street 3D copy of one spot

Read `docs/3d_recipe.md` first. It takes about 15 to 20 extra minutes per spot when started
during research (35 to 45 minutes on its own) and uses the GPU. One build at a time. In a
normal run: at most 1 spot. Say so before starting.

**Which footage:**
1. The team's own videos, then YouTube videos marked **Creative Commons** (`youtube.py search
   ... --cc-only`). Credit them in the video.
2. Any other public YouTube video is allowed only for **internal use**: then the story video
   gets the title card "Internal use only" and `_internal` in its file name, and it must not
   be posted publicly. Tell the owner.
3. Never from Street View, Apple Look Around or other people's photos (their terms forbid it).

The finished fly-through goes to `projects/NAME/3d/<pin_id>/fly.mp4`; `auto_chapters.py` then
uses it as a street chapter for that place.

1. Setup (first time): `python3 tools/doctor.py --3d`. It says how to get the 3D venv
   (pycolmap), Brush, and the viewer packages. Nothing large is in this repo.
2. Pick a short part of one video (20 to 60 seconds). Best: a slow half circle around the
   place, the place kept in the middle of the picture, even light.
3. Note boxes to hide (logos, captions) as parts of the picture: `x0,y0,x1,y1`, e.g. `0.8,0,1,0.15`.
4. Run (one at a time, in the background):
   `SPLAT_DIR=$PWD/projects/NAME/3d tools/splat/build_one.sh TRY /full/path/video.mp4 START SECONDS FPS "BOXES"`
   For walks add `MAPPER=global`. It stops early if fewer than half the frames are placed.
5. Compare: `SPLAT_DIR=$PWD/projects/NAME/3d python3 tools/splat/compare.py TRY`
   (real frames / copy from the same spots / copy moved aside). It uses the longest-trained copy
   and writes `out/TRY/fly_TRY.mp4`. If the copy is usable, give it to the place it shows:
   `mkdir -p projects/NAME/3d/PIN && cp projects/NAME/3d/out/TRY/fly_TRY.mp4 projects/NAME/3d/PIN/fly.mp4`
   (PIN = the pin id; if not sure which place it shows, say so in the credit line).
   Quick build inside a normal run: `STEPS=7000` before `build_one.sh` (about 7 minutes).
6. Look around: `SPLAT_DIR=$PWD/projects/NAME/3d node tools/splat/viewer/serve.mjs`, open
   http://127.0.0.1:8765/ (the user opens it; you do not).
7. Write one row per try in `projects/NAME/3d/NOTES.md`: place, source, frames, placed, result.
