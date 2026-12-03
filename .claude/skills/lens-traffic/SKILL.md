---
name: lens-traffic
description: Add-on for the research board - how to reach the place, roads, parking and drop-off, closures and diversions. Switch on for visits, trips, convoys, events, or "check traffic" / "check parking".
---

# Add-on: traffic and parking

Add these questions to the board (`research_board.py add NAME --lens traffic ...`), shaped to the
place. Skip any that do not fit.

1. Best way to reach it (main road, from the nearest airport / railway / bus stand, with distance).
2. Which gate is for vehicles, which for people? Drop-off point?
3. Parking: where, for whom (visitors, staff, buses), free or paid, how many places (only if found).
4. Roads that get closed or jammed on busy days; usual diversions.
5. One-way roads or turns that matter for a convoy or a bus.

**Sources:** OpenStreetMap roads, parking (`capacity` tag), one-ways (`osm_parts.py`); the place's
own "how to reach" page; traffic police notices and news for closures; YouTube drive videos.

**On the map:** routes as lines (`kind: "route"`), closures `"closed"` (red), diversions
`"diversion"` (blue); parking as areas (group "Parking").

**Never guess:** parking capacity, travel times you did not measure. Live traffic is not
available for free: say so.
