# Tools

All tools are free and run on the laptop. Python tools work with Python 3.9 or newer.
`PROJECT` is a name in `projects/` or a folder path.

## The main tools

| Tool | What it does |
|---|---|
| `tools/doctor.py` | checks the Mac has every tool; `--install` installs, asking before each; `--check` is the short session-start line |
| `tools/new_project.py` | makes `projects/NAME/` with project.json, empty data.json, inbox/, STATUS.md |
| `tools/intake.py PROJECT` | reads inbox/: photos and videos -> draft pins (place, direction, time, phone); voice -> text; documents -> "read first"; no place -> "needs a place". `--place FILE=LAT,LNG` places a file by hand |
| `tools/where.py` | position from a Google Maps link (`!3d!4d`), links to check a spot, distance between two positions (AGREE / DISAGREE) |
| `tools/digipin.py` | DIGIPIN (India Post's open 4 m grid code) to and from lat,lng. Tested against the official example |
| `tools/build_map.py PROJECT` | data.json -> `out/<map_file>.kmz` + `_live.kml` (reloads every 5 s), dated backup, one line in STEPS.md; `--balloon ID` opens one pin |
| `tools/check_repeats.py PROJECT` | fails if a fact is in two videos of one set; prints the "what is where" list |
| `tools/make_story.py PROJECT VIDEO` | chapter list -> story for the renderer; stops on missing pictures, drafts, repeats; marks unsure facts |
| `tools/make_audio.py PROJECT VIDEO` | speaks every line with the Mac voice, works out the timing |
| `tools/render/render.mjs PROJECT VIDEO` | draws the video in a hidden Chrome window; `--stills 3,10` for quick pictures |
| `tools/render/render_parallel.sh DIR VIDEO N` | renders in N parts side by side, then joins them |
| `tools/checkpoint.sh PROJECT save/list/restore` | local save points of one project (git, no remote) |
| `tools/earth/earth_start.sh PROJECT` | starts Google Earth Pro safely, then loads the live map |
| `tools/earth/earth_shot.sh OUT.jpg` | picture of the Google Earth window (needs Screen Recording permission) |
| `example/make_example.py` | makes the made-up example project and runs it end to end |

## 3D (experimental)

`tools/splat/`: `prep.py` (frames and masks), `sfm.py` (camera positions, COLMAP), `poses.py`,
`boxmask.py`, `build_one.sh` (the whole recipe), `compare.py` (comparison picture), `georef.py`
(put a copy on the map by hand-picked points), `viewer/` (look around, pictures, clips).
All need `SPLAT_DIR=projects/NAME/3d`. See `docs/3d_recipe.md`.

## What it costs

| Part | Cost | Note |
|---|---|---|
| Python, exiftool, ffmpeg, node, whisper-cpp, COLMAP, Brush | free, open source | run on the laptop |
| Mac `say` voice | free | comes with macOS |
| Google Earth Pro | free | desktop app |
| Satellite pictures in videos | free to use with credit | Esri World Imagery tiles. Keep the credit line "Esri, Maxar, Earthstar Geographics". |
| OpenStreetMap | free | credit "OpenStreetMap contributors" when its data is shown |
| Mappls (an Indian map service) | dropped | not free |
| Google Street View, Apple Look Around | free to look at | checking only; no bulk storing, no 3D from them |

## Where the tools came from

They were built for one real field project and made generic here. Research notes on other field
tools (field apps that record camera direction, self-hosted options, splat tools) are summed up
below.

- **Field apps** that write place, direction and time into photos by themselves: QField and
  Mergin Maps (both can run on your own server). Open Camera (Android) can write direction.
  Test any app with exiftool before trusting it.
- **Street pictures that stay private:** Panoramax is the one open, self-hostable option found.
  Mapillary is public by design: never upload sensitive pictures there.
- **3D:** COLMAP or GLOMAP for camera positions, then Brush or OpenSplat, all on a laptop.
  Phone and cloud 3D apps upload the footage: wrong for sensitive work.
- **Finding a place from a photo alone:** cloud AI tools are unreliable and need an upload.
  A local option is matching against the team's own geotagged photos (hloc with MegaLoc); not tested.
