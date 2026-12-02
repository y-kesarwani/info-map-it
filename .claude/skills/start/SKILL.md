---
name: start
description: The one guided flow for the team. Use for "start", "begin", "I have photos/videos from the field", "make a map", "new job", or when someone opens the kit and does not know what to do. Runs intake, research, map, short videos and review, with a checkpoint after every step.
---

# Start: from field material to a map and short videos

Talk in very simple English. One step at a time. Before each step, say in 2 or 3 lines what you
will do, and wait for "go". On "stop" or "wait", stop at once.

1. **Ask what they have.** "What do you have? Photos, videos, voice notes, documents? About how
   many? Is there a project already?" If a project exists, read its `STATUS.md` and go to the
   step it names under "Next".
2. **Check the Mac.** Run `python3 tools/doctor.py --check`. If something needed is missing,
   run the `setup` skill.
3. **New project.** Run the `new-project` skill (5 questions). Then ask them to put all files
   into `projects/NAME/inbox/` (Finder is fine). Give them `docs/field_guide.md` for next time.
4. **Intake.** Run the `intake` skill. Show: how many draft pins, which files need a place,
   which documents to read first.
5. **Read the team's documents first.** Read every file on the "to read first" list. Write
   the facts you find into `data.json` `facts` with `source` and `how_sure`.
6. **Research.** Run the `research` skill, in small batches. Only questions the map needs.
7. **Check places.** Run the `check-place` skill for every draft pin, with the owner. The
   owner explains each place; do not analyse photos ahead of them.
8. **Build the map.** Run the `build-map` skill. Ask the owner to open it in Google Earth Pro
   and check it. Fix what they say. Repeat until they are happy.
9. **Short videos.** Run the `make-video` skill: 2 or 3 short videos (under 3 minutes each),
   each fact in one video only. Show stills first, then render. The owner checks each one.
10. **Review.** Run the `review` skill: a fresh-eyes review for the owner. Change things only
    after the owner approves.
11. **Wrap up.** Run the `wrap-up` skill: STATUS Now / Next, time per step.

After every step: `tools/checkpoint.sh PROJECT save "<step name>"`, and one line in the
STATUS log. If the user gives a time limit, say up front what fits in it and what does not.
