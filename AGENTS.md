# info-map-it

A kit for Claude Code. Anyone types one line about a place ("tell me about X", "our team is
going to X"); it finds the place, researches it in rounds (web, YouTube, OpenStreetMap, plus any
field photos, videos, voice notes and documents) and gives a summary, a checked map for Google
Earth and a short narrated story video. Any request about a place goes to the `start` skill.

## Hard rules

1. **Everything stays on this laptop.** Real projects live in `projects/`, which git ignores.
   Never commit, push or upload a project, its photos, its map or its videos. Never add a git
   remote to a project folder. Only map tiles are fetched from the internet.
2. **Discuss first, act on "go".** Say what you plan in a few lines. Wait for "go".
   On "stop" or "wait", stop at once.
3. **Simple English.** Short sentences, headings, little reading. Quick questions get a short
   text answer: no pictures, no extra tools.
4. **The checking rule.** A first look is a guess. A second, independent side confirms it. If the
   two disagree, a third check decides. If it is still open, write "Not sure. Assumption: ...".
5. **Every pin, line, area and fact has `how_sure`** (`sure`, `likely` or `not sure`) and its
   `sources`. The map colours pins by it. Unchecked pins stay in the map's Drafts folder.
6. **Each fact is said in one video only.** Every place named in a video has a picture.
   Facts that are not `sure` are marked in the video. `tools/check_repeats.py` must pass.
7. **Checkpoint before risky changes** and after every step: `tools/checkpoint.sh PROJECT save "name"`.
8. **Never `rm -f` in shared folders.** Move old things aside instead.
9. **Never type a password. Never approve a permission prompt for the user.**
10. **Side agents:** at most 2 or 3 at a time, on cheaper models (Opus or Sonnet), each with a
    search budget. Never use a signed-in social media account from a script or a side agent.
11. **Logins:** YouTube is used without login by default. A login (YouTube cookies, other
    social media) only with the user's yes, after telling them the risk; the user logs in
    themselves. Never guess numbers: missing facts are "not found".

## Which file holds what, and who changes it

| File | Holds | Who changes it |
|---|---|---|
| `projects/NAME/project.json` | name, area centre and size, dates, how sensitive, map file name, voice | `new-project` skill, then a person |
| `projects/NAME/data.json` | pins, lines, areas, facts, "needs a place", "to read first" | `intake.py` adds drafts; Claude edits after checks |
| `projects/NAME/inbox/` | field material as it came in | the team; never edited |
| `projects/NAME/photos/` | pictures used on the map and in videos | `intake.py`; Claude adds checked pictures |
| `projects/NAME/videos/*.json` | one short chapter list per video | `make-video` skill |
| `projects/NAME/out/` | the map (`.kmz`, `_live.kml`) and finished videos | tools only, never by hand |
| `projects/NAME/build/VIDEO/` | working files of one video | tools only |
| `projects/NAME/STATUS.md` | Now / Next at the top, dated log below | `wrap-up` skill |
| `projects/NAME/STEPS.md`, `backups/` | one line and one copy per map build | `build_map.py` only |
| `tools/` | the tools (list in `docs/tools.md`) | a person, by hand. Add every new tool to `docs/tools.md` at once. |
| `docs/` | field guide, lessons, tools, data format, 3D recipe | a person, by hand |
| `example/` | the made-up example (Saltmere) | a person, by hand |

## How work flows

Use the `start` skill. Its steps are the other skills:
`setup` -> find the place (`find_place.py`, `osm_parts.py`) -> research board -> `research` in
rounds (with the `lens-*` add-ons it switches on, and `intake` when there is field material)
-> `check-place` -> `build-map` (owner checks) -> summary + `make-video` story (owner checks)
-> `review` -> `wrap-up`. `checkpoint` after every step. `make-3d` for every spot with usable street footage,
`social` only when the user asks.

The data format is in `docs/data_format.md`. Lessons from earlier work are in `docs/lessons.md`.
Read them before a big job.

## Sources and pictures

- Positions: OpenStreetMap, or Google Maps (the `!3d..!4d..` numbers in the address; `tools/where.py`).
- Street View and Apple Look Around: screenshots for checking inside the team only. Never store
  them in bulk. Never build 3D from them. Both companies' terms forbid it.
- Street 3D: from the team's own videos or any public YouTube video, best footage first, each
  credited. If any of it is not Creative Commons, set `"internal_only": true` in project.json: the
  video then carries an "Internal use only" tag.
- Photos in videos: the team's own, free-licence (credited), or screenshots the owner supplies.
  Never copy photos other people uploaded to Google Maps.
- X/Twitter is a good source, but only read slowly and by hand by a person. Never scripted.

## Writing

Simple words. Numbers with their unit. Say where a fact came from and how sure it is.
Do not write real project names, places or people into any file outside `projects/`.
Run `date +%H:%M` before writing a time into STATUS.md.
