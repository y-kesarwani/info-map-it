---
name: lens-airspace
description: Add-on for the research board - can a drone fly here? Airports and helipads nearby, no-fly zones, permissions. Switch on for drone demos, aerial filming, or "check airspace".
---

# Add-on: airspace and drones

Add these questions to the board (`research_board.py add NAME --lens airspace ...`), shaped to the
place. Skip any that do not fit.

1. Nearest airport and helipads, with distance.
2. Which drone zone the place is in (in India: green / yellow / red on the official Digital Sky
   airspace map). Other countries: their official drone map.
3. What permission is needed for the planned flight, and who gives it.
4. Places nearby that must not be flown over (defence areas, government buildings, crowds).

**Sources:** `osm_parts.py NAME --extra aerodrome,helipad`; the official drone rules and airspace
map of the country; the place's own rules.

**If the official map needs a login:** do not log in for the user. List airports and helipads from
OpenStreetMap with distances, and write "Check the official airspace map by hand: <link>" as an
open topic.

**On the map:** airports and helipads as pins, group "Airspace"; a ring of the distance that
matters (e.g. 5 km around an airport) as an area.

**Never guess:** the zone colour. Only from the official map.
