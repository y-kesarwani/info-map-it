---
name: build-map
description: Build the Google Earth map (KMZ + live KML) of a project from its data.json. Use for "build the map", "update the map", "show me the map", or after any change to pins, lines, areas or photos.
---

# Build the map

1. Run `python3 tools/build_map.py NAME --note "<what changed, one line>"`.
   It checks the map file parses, writes `out/<map_file>.kmz` and `out/<map_file>_live.kml`,
   saves a dated backup and adds one line to `STEPS.md`.
2. First time only: tell the owner to open the `_live.kml` file in Google Earth Pro, once. It
   reloads the map by itself every 5 seconds, so later builds show up on their own.
   If Google Earth Pro is closed or crashed: `tools/earth/earth_start.sh NAME`.
3. Ask the owner to look and say what is wrong. Fix `data.json`, build again.
4. To show one pin's pop-up: `python3 tools/build_map.py NAME --balloon PIN_ID`, wait about
   10 seconds, then build normally again so it closes.
5. Picture of the Google Earth window (only if the owner wants it, and only when no other job
   uses the screen): `tools/earth/earth_shot.sh OUT.jpg --front`.
6. Checkpoint: `tools/checkpoint.sh NAME save "Map: <what>"`.

Folders in the map: 1 Places (checked), 2 Lines, 3 Areas, 4 Drafts (not checked yet).
To go back: open a `.kmz` in `backups/`, or `tools/checkpoint.sh NAME restore N`.
