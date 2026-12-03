---
name: lens-crowd
description: Add-on for the research board - where people gather, when it gets busy, and how they move. Switch on for events, matches, rallies, festivals, visits on busy days, or "check crowd".
---

# Add-on: crowd

Add these questions to the board (`research_board.py add NAME --lens crowd ...`), shaped to the
place. Skip any that do not fit.

1. Where do people gather (main gate, ground, hall, food area, stop or station)?
2. When is it busy (time of day, day of week, event days)? Any event on the visit date?
3. How do people walk in and out (main paths, bottlenecks, one-way gates)?
4. Past crowd problems at this place (news): pushes, closures, long queues.

**Sources:** news about past events, the venue's own event pages, YouTube event videos (crowd
seen on screen, with the second), OpenStreetMap paths and gates.

**On the map:** crowd places as areas (`kind: "zone"`, group "Crowd") with a note of when they
are busy; bottlenecks as pins.

**Never guess:** crowd size numbers. Only a number with a source; else "not found".
