---
name: lens-weather
description: Add-on for the research board - weather on the date, rain, heat, wind, fog, and which parts of the place are open ground or covered. Switch on for outdoor work, drone flights, or "check weather".
---

# Add-on: weather and ground

Add these questions to the board (`research_board.py add NAME --lens weather ...`), shaped to the
place and the date. Skip any that do not fit.

1. Usual weather on that date (temperature, rain, wind, fog, sunrise and sunset).
2. Forecast, if the date is within the next 10 days.
3. Which parts are open ground, which are covered (halls, sheds) - useful if it rains.
4. Ground that floods or gets muddy (news, videos).

**Sources:** a free forecast service without a key (for example Open-Meteo), climate averages,
news, YouTube videos from the same season, OpenStreetMap (covered buildings, open grounds).

**On the map:** covered places as a group "Shelter"; flood-prone spots as pins with a note.

**Never guess:** a forecast more than 10 days ahead. Use "usually" with the averages instead.
