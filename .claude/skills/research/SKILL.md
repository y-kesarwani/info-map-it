---
name: research
description: Research a place in rounds until every topic on the research board is checked or honestly not found, from the web, YouTube (always on, no login by default) and maps, each fact checked from two sides. Use for "research", "find out", "what is known about", "keep researching", or when the start skill reaches this step.
---

# Research in rounds

Only research what the summary, the map or the video needs. Ask the owner only questions that
change the work. The board is the to-do list: `python3 tools/research_board.py gaps NAME`.

## Each round

1. `python3 tools/research_board.py round NAME --start`
2. Take the open topics, most important first (core topics first: where, getting in, inside).
3. Work them from these sources, in this order:
   1. **Team documents and transcripts** (if any): read fully, PDFs too.
   2. **Official sites** (the place's own site, government, operator) and **news**.
   3. **YouTube and Shorts - always** (`tools/youtube.py`, no login by default):
      `search NAME "query"`, then `captions NAME ID` (spoken words with seconds). If a video
      has no captions: `listen NAME ID` (speech to text on this laptop). A spoken fact keeps
      its source as `<channel>, <upload date>, <link>&t=<second>s`.
      If YouTube blocks ("sign in to confirm"): the tool waits and retries; then ask the user
      once: skip it, or use their browser login (`--cookies-from-browser`) after telling them
      the risk (a signed-in account can be limited or suspended for scripted use). Their choice.
   4. **Maps**: OpenStreetMap (already pulled by `osm_parts.py`), Google Maps positions
      (`tools/where.py`), Street View and Apple Look Around for checking (see `check-place`).
   5. **Other social media** only through the `social` skill, when the user asks.
4. **Write every fact** into `data.json` `facts`:
   `{"id": "f_...", "text": "...", "source": "<site, date, link>", "how_sure": "...", "pins": [...]}`
   and link it: `research_board.py link NAME --topic t_x --fact f_y`.
   One source = `likely` at best. Two independent sources that agree = `sure`. If they disagree,
   a third decides; else `not sure` with "Assumption: ...".
5. When a topic was searched well and nothing was found, say so:
   `research_board.py mark NAME --topic t_x --not-found --note "searched: site A, news, 6 videos"`.
   **Never guess a number** (parking places, crowd size, distances you did not measure).
6. `research_board.py round NAME --end --searches N --note "..."`, then `show NAME` to the user
   in a few lines. Checkpoint: `tools/checkpoint.sh NAME save "Research round N"`.

## Keep going

Start the next round on the remaining gaps while budget is left (default 3 rounds, 60 searches,
30 minutes; `show` prints what is left). New topics found on the way may be added
(`research_board.py add`). Stop when every topic is `checked` or `not found`, or the budget ends;
then give the gap list plainly.

## Before the summary and video: tidy

- Two facts that say the same thing: keep the best-sourced one, unlink the other from the board.
- Two numbers that disagree (for example a distance): make the weaker one `not sure` and say
  both in its text, or measure it yourself (`tools/where.py`).
- Two pins for the same place (helpers may name it differently): keep one, move the sources.
- Facts about the search itself ("OpenStreetMap has no ...") are notes, not facts.
- OpenStreetMap is often thin outside big cities (no gates, courts or parking mapped). Then take
  positions from Google Maps search pages (read the `!3d..!4d..` numbers of each place link),
  and say so in the source.
- Core topics you add join a video chapter: `--chapter t_where|t_getting_in|t_inside` on
  `research_board.py add` (default: inside).

## Side agents

At most 2 or 3 at once, on cheaper models, each with one or two topics, a search budget
(about 15 searches) and the files to read. Each writes its own findings file
(`projects/NAME/research/roundN_X.json`, format in `tools/merge_findings.py`), never data.json;
then `python3 tools/merge_findings.py NAME projects/NAME/research/roundN_*.json` adds and links
everything. Never give a side agent a signed-in account.

## Downloads

Saved public videos go in `projects/NAME/research/downloads/` and are listed in
`research/DOWNLOADS.md` (link, channel, licence, why). `yt-dlp` needs `-4` or it can hang.
