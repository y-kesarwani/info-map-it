---
name: make-3d
description: Build street 3D copies (Gaussian splats) of the key spots from public or team videos, on this laptop, for the story video. Use when the start skill finds street footage, or the user asks for 3D, "3D copy", "splat", "more street view", or "walk around the place".
---

# Make street 3D copies

Read `docs/3d_recipe.md` first. **More is better:** build a copy for every key spot that has usable
footage (gate, entrance road, main building, ground, parking). Each quick build (`STEPS=7000`) takes
about 7 to 10 minutes on the GPU, one build at a time, started during research. Say the count and
the extra minutes before starting ("4 spots, about 35 extra minutes"); the user can say fewer.

**Which footage:** the best footage wins, whatever its licence.
1. The team's own videos.
2. Any public YouTube video or Short (`youtube.py search`; walk-throughs, campus tours, drives,
   drone shots). Best: slow, steady, the place kept in the middle. Credit every video used
   (channel, title, link) in `project.json` `credits`.
3. If any footage is not Creative Commons, set `"internal_only": true` in `project.json`: the video
   then carries an "Internal use only" tag on every frame; name the file `*_internal.mp4`. Tell the
   owner in one line. This keeps the team safe if a clip is ever posted publicly; it does not
   limit what is built.
4. Not from Street View or Apple Look Around (their terms forbid copying; use them only to check).

**Finding footage:** search each key place by name plus "walk", "tour", "drive", "gate", "drone"
(`youtube.py search NAME "..." --n 8`). Look at a contact sheet (one frame every 20 s) to find the
steady parts. One video can give several spots (different time ranges).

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
