#!/usr/bin/env python3
"""Small helper for checking a place from two sides.

    python3 tools/where.py "https://www.google.com/maps/place/...!3d12.0030!4d88.0012..."
          -> reads the exact position from a Google Maps address (the !3d..!4d.. numbers; @lat,lng is only the view)
    python3 tools/where.py 12.0030,88.0012
          -> prints links to open the spot in OpenStreetMap, Google Maps, Street View and Apple Maps, and its DIGIPIN
    python3 tools/where.py 12.0030,88.0012 12.0031,88.0013
          -> the distance between two positions, and whether they agree (within --agree metres, default 25)

Positions can also be a DIGIPIN (India only). Nothing is sent anywhere: it only prints.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import distance  # noqa: E402
import digipin  # noqa: E402


def parse(text):
    m = re.search(r"!3d(-?\d+\.\d+)!4d(-?\d+\.\d+)", text)
    if m:
        return float(m.group(1)), float(m.group(2)), "Google Maps place (!3d!4d)"
    if digipin.looks_like(text):
        lat, lng = digipin.decode(text)
        return lat, lng, "DIGIPIN"
    m = re.search(r"@(-?\d+\.\d+),(-?\d+\.\d+)", text)
    if m:
        return float(m.group(1)), float(m.group(2)), "Google Maps VIEW centre (@): not the place itself, use with care"
    m = re.search(r"(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)", text)
    if m:
        return float(m.group(1)), float(m.group(2)), "typed in"
    sys.exit(f"Cannot read a position from: {text}")


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    agree = float(sys.argv[sys.argv.index("--agree") + 1]) if "--agree" in sys.argv else 25
    if "--agree" in sys.argv:
        a.remove(str(sys.argv[sys.argv.index("--agree") + 1]))
    if not a:
        print(__doc__)
        return
    pts = [parse(x) for x in a]
    for lat, lng, how in pts:
        print(f"{lat:.6f}, {lng:.6f}   ({how})")
        try:
            print(f"  DIGIPIN      {digipin.encode(lat, lng)}")
        except ValueError:
            pass
        print(f"  OpenStreetMap https://www.openstreetmap.org/?mlat={lat:.6f}&mlon={lng:.6f}#map=19/{lat:.6f}/{lng:.6f}")
        print(f"  Google Maps   https://www.google.com/maps/search/?api=1&query={lat:.6f},{lng:.6f}")
        print(f"  Street View   https://www.google.com/maps/@?api=1&map_action=pano&viewpoint={lat:.6f},{lng:.6f}")
        print(f"  Apple Maps    https://maps.apple.com/?ll={lat:.6f},{lng:.6f}&z=19   (Look Around: in the Mac Maps app)")
    if len(pts) == 2:
        d = distance(pts[0][:2], pts[1][:2])
        verdict = "AGREE" if d <= agree else "DISAGREE: a third check decides"
        print(f"\nDistance {d:.1f} m -> {verdict} (limit {agree:.0f} m)")


if __name__ == "__main__":
    main()
