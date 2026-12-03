---
name: lens-safety
description: Add-on for the research board - nearest police, hospital and fire station, emergency exits, cameras and guards, and past incidents. Switch on for visits, events, security work, or "check safety".
---

# Add-on: safety

Add these questions to the board (`research_board.py add NAME --lens safety ...`), shaped to the
place. Skip any that do not fit.

1. Nearest police station, hospital with emergency, fire station: name, distance, road to it.
2. Emergency ways out of the place (gates that can open for ambulances).
3. Cameras or guards seen at the gates (only from pictures or videos, with the source).
4. Past incidents near the place (news, with dates).

**Sources:** `osm_parts.py NAME --extra police,hospital,fire_station` (nearest 3 of each);
official sites; news; YouTube and Street View / Apple Look Around for cameras and guards
(checking only).

**On the map:** group "Nearby help" for police, hospital, fire; cameras as pins only when seen
from two sides.

**Never guess:** camera counts, response times. Do not write anything that could help someone
harm people; this is for planning a safe visit.
