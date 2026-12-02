#!/bin/zsh
# Take a picture of the Google Earth Pro window only (not the whole screen).
# Usage: earth_shot.sh OUTPUT.jpg [--front]
#   --front  bring Google Earth Pro to the front first
# Needs Screen Recording permission for the app this runs in (System Settings >
# Privacy & Security > Screen & System Audio Recording). The window must be visible
# on screen; a window hidden behind a full-screen app cannot be captured.

TOOLS="${0:A:h}"
OUT="$1"
[ -z "$OUT" ] && { echo "Usage: earth_shot.sh OUTPUT.jpg [--front]"; exit 2; }
PROC="Google Earth Pro.app/Contents/MacOS/Google Earth"
PID=$(pgrep -f "$PROC" | head -1)
[ -z "$PID" ] && { echo "Google Earth Pro is not running"; exit 1; }

if [ "$2" = "--front" ]; then
  open -a "Google Earth Pro"
  sleep 3
fi

# Largest window that is on screen.
WID=$(swift "$TOOLS/earth_windows.swift" "$PID" 2>/dev/null | grep "onscreen=1" | sort -k6,6nr | awk '{print $2; exit}')
[ -z "$WID" ] && { echo "Google Earth Pro has no window visible on screen"; exit 1; }

TMP="${OUT:r}.tmp.png"
screencapture -x -o -l "$WID" "$TMP" || { echo "Capture failed (is Screen Recording permission on?)"; exit 1; }
sips -s format jpeg -s formatOptions 80 -Z 1800 "$TMP" --out "$OUT" >/dev/null && rm -f "$TMP"
echo "saved $OUT"
