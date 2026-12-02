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
