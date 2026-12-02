# info-map-it

Turn field photos, videos, voice notes and documents into:

- a **checked map** for Google Earth (every place marked sure, likely or not sure), and
- **2 or 3 short videos** that fly over the map and explain it with a computer voice.

Everything runs on your Mac. Nothing is uploaded.

![How it works](docs/flowchart.svg)

## Quick start (3 steps)

1. **Get the kit.** Clone this repo and open the folder in Claude Code (`claude` in the folder).
2. **Check your Mac.** Say "set up". Claude checks the tools and asks before installing anything.
3. **Start.** Say "start". Claude asks what you have and leads you step by step.

Want to see it first? Run the made-up example:

```
python3 example/make_example.py
python3 tools/check_repeats.py example-saltmere
python3 tools/make_story.py example-saltmere 1_the_town
python3 tools/make_audio.py example-saltmere 1_the_town
node tools/render/render.mjs example-saltmere 1_the_town --stills 3,9,13
```

The map is in `projects/example-saltmere/out/`. Open the `_live.kml` file in Google Earth Pro.
(Saltmere is a made-up town in open sea, so the satellite view is only water.)

## Where things are

| Folder | What it is |
|---|---|
| `.claude/skills/` | the steps Claude follows (start, setup, intake, build-map, make-video, ...) |
| `tools/` | the tools. What each one does: `docs/tools.md` |
| `docs/` | field guide for the team, lessons, data format, 3D recipe |
| `example/` | the made-up example |
| `projects/` | **your real projects. Never committed, never uploaded.** |

## For the team in the field

Give them `docs/field_guide.md`. One page.

## Not yet

- Windows and Linux (Mac only for now).
- 3D copies of places: experimental, see the `make-3d` skill.
