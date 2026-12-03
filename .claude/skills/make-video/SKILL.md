---
name: make-video
description: Make the narrated story video (default, one 2-3 min video from the research board) or 2-3 short videos from chapter lists. Use for "make a video", "tell me in a video", "make the videos", "change the video", or when the start skill reaches this step.
---

# Make videos

Facts live ONCE in `data.json`. A video is only a short chapter list. People do not watch long
videos: each video stays under 3 minutes.

**Default: one story video.** `python3 tools/auto_chapters.py NAME` writes `videos/story.json`
(where it is -> getting in -> inside -> one chapter per add-on -> still not known) and
`summary.md`. Views mix by themselves: 3D map with 3D buildings and zoom in/out for checked
places, a street 3D clip where `make-3d` made one, a flat map for places that are not sure.
Then go to step 3 below with VIDEO = `story`.

**Narrator voice:** the Mac voice by default (fast). The owner's own voice is optional:
`project.json` `"voice": "clone"` with a `"voice_cmd"` (see `docs/data_format.md`); it is
slower and makes the video about 12% longer.

**More than one video** (only when the owner asks):

1. **Plan with the owner.** Propose 2 or 3 videos, each with 2 to 4 chapters, and which facts go
   where. Each fact in ONE video only. Wait for "go".
2. **Write the chapter lists**, one file per video, `projects/NAME/videos/<video>.json`:
   ```json
   {"title": "...", "set": "main",
    "chapters": [{"title": "1. The gate", "show": ["p_gate", "l_road", "a_area"], "say": ["f_gate_hours"]}]}
   ```
   `show` = pins, lines and areas to draw. `say` = fact ids, spoken in order.
   Optional: `"voice"` and `"rate"` (Mac `say` voices: `say -v '?'`).
3. **Check repeats:** `python3 tools/check_repeats.py NAME`. Must say OK. Show the owner the
   "what is where" list it prints.
4. **Make the story:** `python3 tools/make_story.py NAME VIDEO`. It stops if a place has no
   picture, a pin is still a draft, or a fact repeats. Fix the cause; do not work around it.
   Facts that are not `sure` are marked by themselves (spoken "Likely:" / "Not sure:" and a badge).
5. **Voice and timing:** `python3 tools/make_audio.py NAME VIDEO`. Read the length it prints.
6. **Stills first:** `node tools/render/render.mjs NAME VIDEO --stills 3,10,20` (seconds).
   Look at them in `build/VIDEO/stills/`. Fix layout before the long render.
7. **Render** in the background (a few minutes per minute of video):
   `node tools/render/render.mjs NAME VIDEO` or faster `tools/render/render_parallel.sh projects/NAME VIDEO 3`.
   Output: `projects/NAME/out/VIDEO.mp4`.
8. **Owner checks** each video. Changes go into `data.json` or the chapter list, then steps 3 to 7.
9. Checkpoint: `tools/checkpoint.sh NAME save "Videos v1"`.

Pictures: the team's own, free-licence (credited in project.json `credits`), or screenshots the
owner supplies. Never photos other people uploaded to Google Maps. The satellite pictures are
Esri World Imagery: keep the credit line.
