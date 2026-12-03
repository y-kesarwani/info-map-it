# Data format

Every project has `project.json` (what it is) and `data.json` (the map). Positions are
`[lat, lng]` (latitude first) in decimal degrees, except inside the video files, where the
renderer uses `[lng, lat]`.

## project.json

| Key | Meaning |
|---|---|
| `name` | folder name, small letters and dashes |
| `title` | shown on the map and in videos |
| `centre`, `size_m` | middle of the area `[lat, lng]` and its radius in metres |
| `dates` | `{"from": "YYYY-MM-DD", "to": "..."}` |
| `sensitive` | `high` or `normal` |
| `language` | language spoken in videos and voice notes (`en`, `hi`, ... or `auto`) |
| `map_file` | output file stem: `out/<map_file>.kmz` and `out/<map_file>_live.kml` |
| `voice`, `rate` | Mac `say` voice and speed for the videos |
| `credits` | lines shown at the end of every video (keep the Esri line) |

## data.json

```json
{
 "pins": [{
   "id": "p_gate", "name": "North gate", "lat": 12.0, "lng": 88.0,
   "kind": "field", "group": "Gates",
   "how_sure": "sure", "draft": false,
   "sources": [{"what": "photo EXIF", "file": "IMG_1.jpg", "time": "...", "device": "..."},
               {"what": "OpenStreetMap", "date": "2027-01-09"}],
   "note": "Not sure. Assumption: ...",
   "photos": [{"file": "gate.jpg", "label": "Gate from the road", "heading": 90}]
 }],
 "lines": [{"id": "l_road", "name": "Main road", "kind": "road", "how_sure": "sure",
            "sources": [], "coords": [[12.0, 88.0], [12.001, 88.001]]}],
 "areas": [{"id": "a_area", "name": "Area to cover", "kind": "ring1", "shape": "circle",
            "center": [12.0, 88.0], "radius": 600, "how_sure": "sure", "sources": []}],
 "facts": [{"id": "f_gate", "text": "The gate opens at six.", "source": "team briefing",
            "how_sure": "sure", "pins": ["p_gate"]}],
 "needs_a_place": [], "to_read_first": [], "intake_done": []
}
```

- `how_sure`: `sure` (two sides agree), `likely` (one good side), `not sure` (guess, or sides disagree).
- `draft: true`: not checked by the owner yet. Shown in the map's Drafts folder. Cannot go in a video.
- Line kinds: `road`, `route`, `walk`, `rail`, `closed`, `diversion`. Area kinds: `ring1`, `ring2`, `zone`.
- An area can also be a polygon: `"coords": [[lat, lng], ...]` instead of `shape`/`center`/`radius`.
- A fact's `pins` are the places it names. Each needs a photo before the fact can go in a video.

## videos/VIDEO.json (chapter list)

```json
{"title": "Part 1: the town", "set": "main", "voice": "Samantha", "rate": 175,
 "chapters": [{"title": "1. Where we are", "show": ["a_area", "l_road", "p_gate"], "say": ["f_gate"]}]}
```

Videos with the same `set` must not share a fact (`tools/check_repeats.py`).

New in v2 (optional keys):
- Top level `"buildings3d": true`: the renderer draws 3D buildings (free OpenStreetMap vector tiles).
- Per chapter `"view"`: `"3d"` (pitched map, zoom in and out), `"flat"` (straight down, for places
  that are not sure) or `"street"` with `"clip": "3d/<pin_id>/fly.mp4"` (a street 3D fly-through).
  A street chapter shows its first line on the 3D map, then plays the clip. With several places
  that have a copy: `"clips": {"p_gate": "3d/p_gate/fly.mp4", ...}`; a line about a place plays
  its own copy, other lines take turns.
- project.json `"internal_only": true`: footage not under Creative Commons was used; every frame
  carries an "Internal use only" tag.
- Per chapter `"say_text": ["..."]`: free lines said as they are (open questions); not facts.
- Per chapter `"allow_drafts": true`: this chapter may show draft places (otherwise drafts stop the build).
- Per chapter `"allow_no_photo": ["p_x"]`: these places are named without a picture; the video says so.
- `tools/auto_chapters.py` writes `videos/story.json` this way from the research board.

## research_board.json (the research to-do list)

```json
{"place": "...", "purpose": "...", "date": "", "lenses": ["traffic", "safety"],
 "budget": {"rounds": 3, "searches": 60, "minutes": 30},
 "rounds": [{"n": 1, "started": "HH:MM", "ended": "HH:MM", "searches": 14, "note": "..."}],
 "topics": [{"id": "t_parking", "lens": "traffic", "question": "Where can cars park, and how many?",
             "status": "open", "facts": ["f_..."], "pins": ["p_..."], "note": ""}]}
```

- Core topics (always): `t_where`, `t_getting_in`, `t_inside` (lens `core`). The rest are added by
  Claude for the place and purpose, and by each add-on skill (`lens-*`).
- `status` is worked out from the linked facts: `checked` (a linked fact is `sure`), `likely`,
  `open`; or set to `not found` by hand with a note of what was searched.
- Change it only with `tools/research_board.py`.

## Keys written by the OpenStreetMap tools

- `project.json`: `boundary` (`[[lat, lng], ...]`), `boundary_from`, `centre_from` (by `find_place.py`).
- Pins, lines and areas from `osm_parts.py`: `kind: "osm"` (pins), `group`, `draft: true`,
  `how_sure: "likely"`, `osm_tags` (a few copied tags), sources with `"osm": "way/123"`.
  Nearby help pins also have `distance_m` (straight line from the centre).
- Draft lines and areas go in the map's Drafts folder, hidden until switched on.

## project.json voice (optional)

`"voice": "clone"` with `"voice_cmd": "<command>"` uses the owner's own voice: the command is called
as `<command> "<text>" OUT.wav` for each line. Without it, the Mac `say` voice is used.
