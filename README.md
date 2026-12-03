# info-map-it

Type one line about a place. Get back:

- a **1-page summary**: what was found (and how sure), and what was not found,
- a **checked map** for Google Earth (every place marked sure, likely or not sure), and
- a **short story video** (2-3 min, narrated) that flies over the place in 3D.

It researches the web, YouTube and OpenStreetMap in rounds until every question is answered or
honestly marked "not found". Field photos, videos, voice notes and documents make it better.
Everything is made on your Mac. Your projects are never uploaded.

![How it works](docs/flowchart.svg)

## Quick start

1. **Get the kit.** Clone this repo and open the folder in Claude Code (`claude` in the folder).
2. **Check your Mac.** Say "set up". Claude checks the tools and asks before installing anything.
3. **Ask in one line**, for example:
   - `tell me about <place>`
   - `our team is going to visit <place> on 15 Dec for a drone demo`
   - `make a video about <place>`
   - `I have photos from the field` (it asks for the files)

   More context gives sharper results, but one line is enough. A normal run takes about 45
   minutes, plus about 7 to 10 minutes for each street 3D spot it finds footage for.

**Add-ons** switch on by themselves from your line, or ask for them: crowd, traffic and parking,
safety, airspace (drones), events and calendar, weather. They are skills in `.claude/skills/lens-*`;
copy one to make your own.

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
- Street 3D needs good slow footage of a spot; many places get the 3D map view only.
- Crowd numbers, parking capacity and live traffic are often not online: shown as "not found", never guessed.
