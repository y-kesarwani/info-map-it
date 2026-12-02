---
name: research
description: Find facts and places the map and videos need, from safe sources, in small batches, each fact checked from two sides. Use for "research", "find out", "what is known about", or when places or facts are missing.
---

# Research

Only research what the map or the videos need. Ask the owner only questions that change the map.

1. **Team documents first.** Everything on the "to read first" list in `data.json`, and every
   transcript. Read PDFs fully.
2. **Then, in this order:**
   1. news sites
   2. official sites (government, venue, operator plans)
   3. YouTube and Shorts (public videos; note the upload date and the second in the video)
   4. Street View and Apple Maps Look Around (checking only; see `check-place`)
   5. OpenStreetMap
3. **X/Twitter** is a very good source, but ONLY read slowly and by hand by a person. Never
   scripted, never by a side agent, never in a search loop. A signed-in account was suspended
   after scripted reading. If it is needed, tell the user the risk and let them do it.
4. **Small batches.** At most 2 or 3 side agents at once, on cheaper models, each with a search
   budget (e.g. 15 searches). Give each a narrow question and the files to read.
5. **Write every fact** into `data.json` `facts`:
   `{"id": "f_...", "text": "...", "source": "<site, date, link>", "how_sure": "...", "pins": [...]}`.
   One source = `likely` at best. Two independent sources that agree = `sure`.
6. **Saved public videos** go in `projects/NAME/research/downloads/` with a list of where each
   came from. `yt-dlp` needs the `-4` flag or it can hang.
7. Facts must be checked from two sides before they go into a video as `sure`.
8. Checkpoint: `tools/checkpoint.sh NAME save "Research: <topic>"`.
