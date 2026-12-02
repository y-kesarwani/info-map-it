---
name: check-place
description: Check where a pin really is, from two independent sides, and set how sure it is. Use for "check this place", "is this right", draft pins after intake, or any position before it goes on the main map or into a video.
---

# Check a place

**The rule.** A first look is a guess. A second, independent side confirms it. If the two
disagree, a third check decides. If it is still open, write "Not sure. Assumption: ...".

The owner explains each place. Do not analyse their photos ahead of them. Ask, then check.

1. Take one draft pin. Note its first side (e.g. "photo EXIF").
2. Get a second side. Pick one that does not come from the first:
   - **OpenStreetMap**: search the place; read the position.
   - **Google Maps**: open the place; the exact position is the `!3d..!4d..` numbers in the
     address (the `@lat,lng` is only the view). `python3 tools/where.py "<link>"` reads it.
   - **Street View** or **Apple Maps Look Around** (Mac Maps app): does the picture match the
     team's photo? A screenshot is for checking inside the team only. Never store them in bulk.
     Never build 3D from them. Both companies' terms forbid it.
   - A team member who was there.
3. Compare: `python3 tools/where.py LAT1,LNG1 LAT2,LNG2` says AGREE (within 25 m) or DISAGREE.
4. Set in `data.json`:
   - `how_sure`: `sure` (two sides agree), `likely` (one good side), `not sure` (guess or disagreement)
   - add the new side to `sources` (what, where, date)
   - `note`: if open, "Not sure. Assumption: ..."
   - `name`: the owner's name for the place
   - `draft: false` only when the owner has seen and agreed it
5. Rebuild: `python3 tools/build_map.py NAME --note "Checked: <place>"`.
   To show the owner one pin: `--balloon PIN_ID` (a checking build), then a normal build.
6. Checkpoint after a batch of checks.

The map colours pins: green sure, yellow likely, red not sure. Drafts stay in their own folder.
