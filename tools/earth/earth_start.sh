#!/bin/zsh
# Start Google Earth Pro safely and load a project's live map. Use this after a crash or a restart.
#   tools/earth/earth_start.sh PROJECT        (a folder path or a name in projects/)
#
# The app must be started FIRST and the map opened SECOND. If the app is started together with a
# file, it shows a small question box that can end up hidden behind another window, and the app then
# looks frozen.

TOOLS="${0:A:h}"
REPO="${TOOLS:h:h}"
P="$1"
[ -f "$P/project.json" ] || P="$REPO/projects/$1"
[ -f "$P/project.json" ] || { echo "Use: earth_start.sh PROJECT"; exit 2; }
STEM=$(python3 -c "import json,sys;p=json.load(open(sys.argv[1]));print(p.get('map_file') or p['name']+'_map')" "$P/project.json")
LIVE="$P/out/${STEM}_live.kml"
[ -f "$LIVE" ] || { echo "No map yet. Run: python3 tools/build_map.py $1"; exit 1; }
APP="Google Earth Pro"
PROC="Google Earth Pro.app/Contents/MacOS/Google Earth"

if pgrep -f "$PROC" >/dev/null; then
  echo "Google Earth Pro is already running. Nothing done."
  echo "If the map is missing from the left panel, use File > Open > $LIVE"
  exit 0
fi

# The start-up tips window can cover question boxes, so keep it off.
defaults write com.google.GoogleEarthPro enableTips -bool false

open -a "$APP" || { echo "Could not start $APP"; exit 1; }

# Wait (up to about 60 s) for the main window, then give it a moment to settle.
for i in {1..30}; do
  sleep 2
  PID=$(pgrep -f "$PROC" | head -1)
  [ -n "$PID" ] && swift "$TOOLS/earth_windows.swift" "$PID" 2>/dev/null | grep -q "title=Google Earth Pro" && break
done
sleep 6

open -a "$APP" "$LIVE"
echo "Google Earth Pro started. The map is loading from $LIVE"
