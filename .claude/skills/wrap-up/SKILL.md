---
name: wrap-up
description: End a work session on a project. Update STATUS (Now / Next on top, dated log below), note time per step, list new tools. Use for "wrap up", "stop for today", "we are done", or when work stops.
---

# Wrap up

1. Run `date +%H:%M` first. Never guess a time.
2. Update `projects/NAME/STATUS.md`. Keep it short:
   - **Now** (top): where things stand, 2 to 4 lines.
   - **Next**: the next 1 to 3 steps.
   - **Open questions for the owner**.
   - **Log** (below): one dated line per step done, newest last.
3. **Time per step.** Add one line per step to the log, like "Intake: 6 min; map: 12 min;
   video render: 9 min". It makes the next run faster to plan.
4. **New tools.** If any tool was made or changed, add it to `docs/tools.md` and the table in
   `AGENTS.md` now. Generic tools go in `tools/`; project-only scripts stay in the project.
5. **Lessons.** A new lesson that would help any project goes in `docs/lessons.md`, in generic
   words (no place or project names).
6. Checkpoint: `tools/checkpoint.sh NAME save "End of session"`.
7. Tell the user in 3 lines: what was done, what is next, what they must answer.
