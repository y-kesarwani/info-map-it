---
name: start
description: The one simple front door. Use for any request about a place or a visit, in any words - "tell me about X", "our team is going to X", "make a video about X", "map X", "I have photos from the field", "start", "new job" - or when someone opens the kit and does not know what to do. One line is enough. It finds the place, researches it in rounds, and gives a summary, a map and a short story video.
---

# Start: one line in, summary + map + story video out

Talk in very simple English. The user may not be technical: never ask technical questions.
Before each big step say in 2 or 3 lines what you will do and wait for "go". On "stop" or "wait",
stop at once. If the user gives a time limit, say up front what fits and what does not.

## 1. Understand the line

From what the user typed, take out:
- **place** (required), **purpose** (visit, event, drone demo, survey...), **date**, **how many people**,
  and what they want back (summary, map, video - default: all three).
- Ask at most 2 short questions, only if the answer changes the work (usually the date and the
  purpose). If the user gives more context, use it: it makes the research sharper.
- If the user already has photos, videos, voice notes or documents from the field, also do the
  **field branch** (step 4b).

## 2. Plan in a few lines and wait for "go"

Say: the place you understood, the add-ons you will switch on, and the time. Default run: about
45 minutes, plus about 7 to 10 minutes for each street 3D spot (as many as have usable footage;
say the number). Pick add-ons (skills `lens-*`) from the line:

| If the line mentions... | switch on |
|---|---|
| a visit, a trip, reaching, a convoy | `lens-traffic`, `lens-safety` |
| an event, a crowd, a match, a rally, a festival | `lens-crowd`, `lens-events`, `lens-traffic` |
| a drone, flying, aerial | `lens-airspace`, `lens-weather` |
| outdoor work, a ground, a date in a rainy or hot season | `lens-weather` |
| security, VIP, protection | `lens-safety`, `lens-crowd`, `lens-traffic` |

At most 3 or 4 add-ons per run. The user can add or drop one ("also check crowd").

## 3. Set up the project (no questions to the user)

1. `python3 tools/doctor.py --check`. If something needed is missing, run the `setup` skill.
2. `python3 tools/find_place.py "PLACE"` - show the candidates in one line each. Pick the obvious
   one yourself; ask only if two are equally likely. Then
   `python3 tools/find_place.py "PLACE" --project NAME --pick N` (NAME = short, small letters, dashes).
3. `python3 tools/research_board.py init NAME --place "..." --purpose "..." --date ... --lenses a,b`
4. Add the topics YOU work out for this place and purpose (`research_board.py add`), plus the
   questions of each add-on skill. Keep it short: 6 to 15 topics in all. Do not use a fixed
   list: a campus needs different topics than a stadium or a market.
5. `python3 tools/osm_parts.py NAME --extra <what the add-ons need>` - gates, buildings, courts,
   parking, roads and nearby help become draft pins.
6. `tools/checkpoint.sh NAME save "Place found"`.

## 4. Research in rounds (the `research` skill)

Round after round on `research_board.py gaps NAME`, until every topic is `checked` or honestly
`not found`, or the budget ends. Show the short board (`research_board.py show NAME`) after each
round. YouTube is always used. Checkpoint after each round.

**4b. Field branch** (only if the user has field material): ask them to put the files in
`projects/NAME/inbox/` (photos and videos sent on WhatsApp "as Document" keep their place and
time), then run the `intake` skill and read the documents on the "read first" list before the
next research round.

## 5. Check places and build the map

1. `check-place` skill for the key places (main gate, venue, parking): a second side for each.
2. `python3 tools/build_map.py NAME --note "..."`. Tell the user how to open it (the `_live.kml`
   in Google Earth Pro). **Stop 1:** the owner looks; fix what they say.

## 6. Summary and story video

1. `python3 tools/auto_chapters.py NAME` - writes `summary.md` and `videos/story.json`.
   Show the summary. It must list what was NOT found as plainly as what was found.
2. Street 3D (every spot with usable footage): as soon as research finds street footage of a
   key place (any public YouTube video, or the team's), run the `make-3d` skill for it, during
   research, not after. Each finished copy plays in the chapter that shows its place.
3. `make-video` skill for `story`: stills first (**stop 2**: the owner looks), then the render.
   One story video, 2 to 3 minutes, with a narrator voice. More videos only if the owner asks.

## 7. Review and wrap up

`review` skill (fresh eyes, for the owner; change only what the owner approves), then
`wrap-up` (STATUS Now / Next, time per step).

After every step: `tools/checkpoint.sh NAME save "<step>"` and one line in the STATUS log.
