---
name: new-project
description: Start a new project folder in projects/. Use for "new project", "new job", "new place", or when the start skill reaches this step.
---

# New project

1. Ask these 5 questions, one or two at a time. Offer the default when they do not know.
   - **Name?** A short folder name, small letters and dashes (e.g. `riverside-market`), and a title.
   - **Where is the middle of the area?** A Google Maps link, "lat,lng", or a DIGIPIN.
     For a Google Maps link, read the position with `python3 tools/where.py "<link>"`.
   - **How big is the area?** Radius in metres. Default 2000.
   - **Which dates?** The event or survey dates, if any.
   - **How sensitive?** `high` (default) or `normal`. Both keep everything on the laptop.
   Also ask which language people speak in the videos and voice notes (for speech to text).
2. Run:
   `python3 tools/new_project.py --name NAME --title "TITLE" --centre LAT,LNG --size 2000 --from YYYY-MM-DD --to YYYY-MM-DD --sensitive high --language en`
3. Save the first checkpoint: `tools/checkpoint.sh NAME save "Project started"`.
4. Tell the user: put all field files into `projects/NAME/inbox/`. Give them `docs/field_guide.md`.
