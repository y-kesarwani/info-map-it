# 3D copies: the recipe (experimental)

A 3D copy (Gaussian splat) is built from the frames of one short video. It looks right from near
the camera's own path. Further away it turns to fog and streaks. It is good for context, not for
measuring.

## The recipe that works

1. **Footage:** a slow, continuous shot. Best: a **slow half circle** around the place, the
   place kept in the middle, even light (cloudy is fine). Straight drives and straight drone
   flights work only along their own path. Fast drones, speeded-up video and many short cuts
   give soft, streaky copies.
2. **Frames:** 20 to 60 seconds at 2 to 5 frames a second (about 100 to 250 frames).
3. **Hide** logos, captions and drawn lines with boxes (`--maskbox x0,y0,x1,y1`, parts of the
   picture). Make the box big enough: half a logo left in shows up as a smear.
4. **Camera positions** with COLMAP: `--camera SIMPLE_RADIAL --undistort` (one number for the lens
   bending). Without it the edges blur. `OPENCV` (many numbers) failed on a straight flight.
5. **Mapper:** the default (incremental) is good for drives and drones. For walks use
   `MAPPER=global`: the default one got stuck on a walk where global placed every frame.
6. **Stop early** if fewer than half the frames are placed (the script does this).
7. **Build** with Brush, 15,000 steps, max 1280 px. About 15 to 35 minutes on an Apple Silicon Mac.
8. **Check** with the comparison picture: real frames, the copy from the same spots, the copy
   moved aside. A copy that holds when moved aside is a good one.

## Rules

- **One build at a time.** It uses the GPU.
- **Only** the team's own videos or free-licence footage. Never Street View or Apple Look Around
  (their terms forbid 3D from their pictures). Never other people's photos.
- `yt-dlp` (for saving public videos) needs the `-4` flag or it can hang.
- Big files stay out of git: Brush, the Python venv, node_modules and `.ply` files.

## Getting the tools (not in this repo)

- Python 3.11 venv with `pycolmap numpy pillow`: `python3 tools/doctor.py --3d` prints the command.
- Brush (free, open source, Apache-2.0): download the Apple Silicon build from
  github.com/ArthurBrussee/brush/releases and unpack it so the app is at `tools/splat/brush/brush_app`.
- Viewer: `npm install --prefix tools/splat/viewer`.
