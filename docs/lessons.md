# Lessons from earlier work

Generic lessons. Add new ones in the same short style. No place or project names here.

## Working with the owner

- Discuss first. Act only on "go". Stop at once on "stop" or "wait".
- Quick questions get a short text answer. No drawn pictures unless asked.
- When the owner gives a time limit, say up front what fits and what does not, before starting.
- Ask for the owner's own screenshot early when the output is shown in an app you cannot see
  (a slide deck, Google Earth). A preview made another way can differ.
- The owner explains each location. Do not analyse photos ahead of them.
- Show a "what is where" list (which fact is in which video) before videos are posted.

## Checking

- A first look is a guess. Many first guesses were wrong in small ways: a gate on the wrong side,
  a video of a different year, a place one street off. A second side caught them.
- Write "Not sure. Assumption: ..." instead of leaving a guess unmarked.
- Online facts: check from two sides and cite the source and date.
- A video's upload date is not the filming date. Look for clues (building works, signs).
- The OpenStreetMap Overpass service is sometimes busy. A satellite picture is a fine fallback
  for checking a place.

## Field material

- Normal WhatsApp copies carry no location and no time inside. The date is in the file name.
- A phone video usually holds one position (the start), not a track.
- Speech to text: force the right language. Letting the tool guess, or forcing a near
  language, gives rubbish. Convert the sound to 16 kHz mono first.

## Videos

- People do not watch long videos. Make 2 or 3 short ones instead of one long one.
- Each fact in one video only. Repeats were the most common complaint.
- Every place named needs a picture. Fill gaps from the team's own photos, free-licence photos,
  or frames from public videos (credited, internal use).
- Hand-writing one script file per video made changes slow and led to repeats. Keep facts once
  in data.json and make videos from short chapter lists.
- Make stills first, check the layout, then render. A full render takes many minutes.
- Render in the background. Two videos can render side by side when each has its own build folder.
- A personal recorded voice makes videos about 10 to 15 percent longer than the computer voice.

## Tools and the Mac

- Start Google Earth Pro first, then open the map. Starting it with a file can hide a question
  box and the app looks frozen.
- Claude cannot click inside Google Earth Pro. Open a pin's pop-up with a checking build
  (`--balloon`), then take a picture of the window.
- Note every new tool in `docs/tools.md` the moment it is made. Tools left in a scratch folder
  were lost.
- Every step must use the same build folder for one video. A tool that ignored the build folder
  setting caused a manual copy step.
- System Python on a Mac can be old (3.9). Keep the tools 3.9-compatible.
- Never `rm -f` in shared folders. Move old things aside.

## Research

- Too many side agents at once hit the usage limit and the search cap. Run 2 or 3, each with a
  search budget.
- Signed-in social accounts: heavy scripted reading got an account suspended. Read by hand,
  slowly, and only when the owner agrees after hearing the risk.
- Read the team's own documents before searching the web.
- One-line runs (desk research only, first test on a university campus): 2 rounds with 2 small
  helpers took about 15 minutes. OpenStreetMap had the outline but no gates, courts or parking;
  Google Maps search pages gave the positions. Visitor rules and parking stayed "not found" -
  that is the honest answer, not a failure.
- Helpers write their own findings files; `merge_findings.py` joins the same place found twice.
  Places of different kinds in the same town (a police station and a hospital) are never joined.
- Tidy facts before the story: helpers repeat each other and give different numbers.

## 3D copies

- See `docs/3d_recipe.md`. In short: slow half circles work; straight drives and fast drones
  only work along their own path.
- A hand-held drive from a car (Creative Commons campus video, 24 s at 4 fps, dashboard masked)
  placed 86 of 96 frames and gave a usable street copy in about 7 minutes with `STEPS=7000`.
  Look at a contact sheet of the video first (one frame every 20 s) to find the steady part.
