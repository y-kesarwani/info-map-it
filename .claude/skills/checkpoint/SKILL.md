---
name: checkpoint
description: Save or restore a named save point of one project, on this laptop only. Use for "save a checkpoint", "go back", "undo to before", before any risky change, and after every step of the start flow.
---

# Checkpoint

Save points are kept with git inside the project folder. Local only: never add a remote.

1. **Save:** `tools/checkpoint.sh NAME save "short name"`. It rebuilds the map first, then
   saves data, photos, inbox, notes and chapter lists. Not saved: `build/`, `backups/`, finished videos.
2. **List:** `tools/checkpoint.sh NAME list`.
3. **Go back:** say which checkpoint and what will change, wait for "go", then
   `tools/checkpoint.sh NAME restore N`. The current state is saved first, so nothing is lost.
4. Write one line in the STATUS log: "Checkpoint N: name".

Save one before any risky change, and whenever the user asks.
