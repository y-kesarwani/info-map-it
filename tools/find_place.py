#!/usr/bin/env python3
"""Find a place by its name in OpenStreetMap, and (if you want) start or update a project there.

    python3 tools/find_place.py "Central Park, New York"
          -> lists up to 5 places with that name: what it is, its position, and whether it has a boundary
    python3 tools/find_place.py "Central Park, New York" --project central-park --pick 1
          -> takes place number 1 and writes it into projects/central-park/:
             project.json: centre, size_m (a radius that covers the whole boundary) and boundary
             data.json:    an area "a_boundary" (the outline of the place), how_sure "likely"
             The project is made first (with tools/new_project.py) if it does not exist yet.

Without --pick, place number 1 is taken. If the place has no outline (only a point), the area becomes a
400 m circle around the point, and the tool says so.

Uses the OpenStreetMap search service (Nominatim): one search per run, at most one per second, and results
are kept for a day in projects/.cache/ so the same search is not sent twice. Only the place name is sent.
"""
import argparse
import hashlib
import json
import math
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import REPO, die, distance, load_data, load_json, save_json  # noqa: E402

UA = "info-map-it/2 (map research tool)"
NOMINATIM = "https://nominatim.openstreetmap.org/search"
CACHE = REPO / "projects" / ".cache" / "nominatim"
FALLBACK_RADIUS = 400
MAX_POINTS = 400          # a boundary longer than this is thinned out


def today():
    return date.today().isoformat()


def osm_ref(osm_type, osm_id):
    """('way', 123) or ('W', 123) -> 'way/123'"""
    t = {"N": "node", "W": "way", "R": "relation"}.get(str(osm_type), str(osm_type))
    return f"{t}/{osm_id}"


def osm_source(ref, what="OpenStreetMap"):
    return {"what": what, "date": today(), "osm": ref, "url": f"https://www.openstreetmap.org/{ref}"}


def upsert(items, item):
    """Add item to the list, or update the one with the same id.
    An item the owner has already checked (draft false, or a how_sure we did not set) is left alone.
    Returns 'added', 'updated' or 'kept'."""
    for i, old in enumerate(items):
        if old.get("id") == item["id"]:
            if old.get("draft") is False or old.get("checked_by_owner"):
                return "kept"
            merged = dict(old)
            merged.update(item)
            items[i] = merged
            return "updated"
    items.append(item)
    return "added"


# ---- search ----

def search(query, limit=5):
    CACHE.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha1(f"{query}|{limit}".encode()).hexdigest()[:16]
    cached = CACHE / f"{key}.json"
    if cached.exists() and time.time() - cached.stat().st_mtime < 24 * 3600:
        return json.loads(cached.read_text(encoding="utf-8"))
    params = urllib.parse.urlencode({"format": "jsonv2", "polygon_geojson": 1, "polygon_threshold": 0.00002,
                                     "limit": limit, "q": query})
    time.sleep(1.0)                     # never more than one search a second
    req = urllib.request.Request(f"{NOMINATIM}?{params}", headers={"User-Agent": UA, "Accept-Language": "en"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            found = json.loads(r.read().decode("utf-8"))
    except Exception as e:  # noqa: BLE001
        die(f"The OpenStreetMap search did not answer ({e}). Check the internet and try again in a minute.")
    cached.write_text(json.dumps(found), encoding="utf-8")
    return found


# ---- shapes ----

def ring_area(ring):
    """Rough area of a [lng, lat] ring, only to compare rings."""
    return abs(sum(ring[i][0] * ring[i + 1][1] - ring[i + 1][0] * ring[i][1] for i in range(len(ring) - 1))) / 2


def boundary_of(geo):
    """GeoJSON from Nominatim -> outer ring as [[lat, lng], ...] or None (point or line only).
    A place made of several pieces keeps its biggest piece."""
    if not geo:
        return None, ""
    if geo["type"] == "Polygon":
        ring, how = geo["coordinates"][0], ""
    elif geo["type"] == "MultiPolygon":
        rings = [p[0] for p in geo["coordinates"]]
        ring = max(rings, key=ring_area)
        how = f"biggest of {len(rings)} pieces" if len(rings) > 1 else ""
    else:
        return None, ""
    if len(ring) > MAX_POINTS:
        step = math.ceil(len(ring) / MAX_POINTS)
        ring = ring[::step] + [ring[-1]]
    pts = [[round(lat, 7), round(lng, 7)] for lng, lat in ring]
    if len(pts) > 1 and pts[0] == pts[-1]:
        pts = pts[:-1]
    return pts, how


def centre_of(pts):
    """Middle of a ring of [lat, lng] (area-weighted; falls back to the average)."""
    a = cx = cy = 0.0
    n = len(pts)
    for i in range(n):
        y0, x0 = pts[i]
        y1, x1 = pts[(i + 1) % n]
        cross = x0 * y1 - x1 * y0
        a += cross
        cx += (x0 + x1) * cross
        cy += (y0 + y1) * cross
    if abs(a) < 1e-12:
        return [sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n]
    return [cy / (3 * a), cx / (3 * a)]


def point_in(pt, ring):
    """Is (lat, lng) inside the ring of [lat, lng]?"""
    y, x, inside = pt[0], pt[1], False
    j = len(ring) - 1
    for i in range(len(ring)):
        yi, xi = ring[i]
        yj, xj = ring[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def describe(n, c):
    pts, _ = boundary_of(c.get("geojson"))
    kind = f"{c.get('category', '')}={c.get('type', '')}"
    shape = f"boundary, {len(pts)} points" if pts else "point only (no boundary)"
    return (f"{n}. {c.get('display_name', '')}\n"
            f"   {kind} | {float(c['lat']):.6f}, {float(c['lon']):.6f} | {shape} | {osm_ref(c.get('osm_type'), c.get('osm_id'))}")


# ---- write into a project ----

def make_project(name, title, centre, size):
    """Start the project with the existing tool, so both ways make the same folder."""
    cmd = [sys.executable, str(Path(__file__).resolve().parent / "new_project.py"), "--name", name, "--title", title,
           "--centre", f"{centre[0]:.7f},{centre[1]:.7f}", "--size", str(size)]
    sys.stdout.flush()
    r = subprocess.run(cmd)
    if r.returncode:
        die("Could not make the project (see the message above).")


def write_project(name, c):
    pts, how = boundary_of(c.get("geojson"))
    ref = osm_ref(c.get("osm_type"), c.get("osm_id"))
    title = c.get("name") or c.get("display_name", name).split(",")[0]
    if pts and len(pts) >= 3:
        centre = centre_of(pts)
        size = max(distance(centre, p) for p in pts)
        size = int(math.ceil(size / 10.0) * 10)
    else:
        pts = None
        centre = [float(c["lat"]), float(c["lon"])]
        size = FALLBACK_RADIUS
    centre = [round(centre[0], 7), round(centre[1], 7)]

    pdir = REPO / "projects" / name
    if not (pdir / "project.json").exists():
        make_project(name, title, centre, size)
    project = load_json(pdir / "project.json")
    project["centre"] = centre
    project["centre_from"] = f"OpenStreetMap ({ref}), {today()}"
    project["size_m"] = size
    if pts:
        project["boundary"] = pts
        project["boundary_from"] = f"OpenStreetMap ({ref}), {today()}" + (f", {how}" if how else "")
    else:
        project.pop("boundary", None)
        project.pop("boundary_from", None)
    credit = "Places and outlines: OpenStreetMap contributors (openstreetmap.org/copyright)."
    if credit not in project.setdefault("credits", []):
        project["credits"].append(credit)
    save_json(pdir / "project.json", project)

    data = load_data(pdir)
    area = {"id": "a_boundary", "name": f"{title} (outline from OpenStreetMap)", "kind": "ring1",
            "how_sure": "likely", "sources": [osm_source(ref)],
            "note": "Outline as drawn in OpenStreetMap. Check it on the ground or on the satellite picture."}
    if pts:
        area["coords"] = pts
        for k in ("shape", "center", "radius"):
            area[k] = None
    else:
        area.update({"shape": "circle", "center": centre, "radius": FALLBACK_RADIUS, "coords": None,
                     "name": f"{title} ({FALLBACK_RADIUS} m circle around the OpenStreetMap point)",
                     "note": f"OpenStreetMap has only a point for this place, so this is a {FALLBACK_RADIUS} m circle "
                             "around it. Not sure. Assumption: the place fits inside it."})
        area["how_sure"] = "not sure"
    state = upsert(data["areas"], area)
    # drop the empty keys left over from the other shape
    for ar in data["areas"]:
        if ar["id"] == "a_boundary":
            for k in [k for k, v in ar.items() if v is None]:
                del ar[k]
    save_json(pdir / "data.json", data)

    print(f"\nProject {pdir}")
    print(f"  centre {centre[0]:.6f}, {centre[1]:.6f}, radius {size} m")
    if pts:
        print(f"  boundary: {len(pts)} points from OpenStreetMap {ref}" + (f" ({how})" if how else ""))
    else:
        print(f"  NO boundary in OpenStreetMap (only a point). Used a {FALLBACK_RADIUS} m circle instead.")
    print(f"  data.json: area a_boundary {state}")
    print(f"Next: python3 tools/osm_parts.py {name}   (gates, buildings, parking and more from OpenStreetMap)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("place", help="the place name, for example \"City Hall, Springfield\"")
    ap.add_argument("--project", help="project name (small letters, digits, dashes) to start or update")
    ap.add_argument("--pick", type=int, default=0, help="which place from the list to use (1 = first)")
    a = ap.parse_args()

    found = search(a.place)
    if not found:
        die("Nothing found. Try the name with its town, for example \"Main Station, Springfield\".")
    print(f"Found {len(found)} place(s) in OpenStreetMap for \"{a.place}\":")
    for n, c in enumerate(found, 1):
        print(describe(n, c))
    if not a.project:
        print("\nTo use one:  python3 tools/find_place.py \"...\" --project NAME --pick N")
        return
    pick = a.pick or 1
    if not 1 <= pick <= len(found):
        die(f"--pick must be between 1 and {len(found)}")
    if not a.pick and len(found) > 1:
        print("\n(no --pick given: taking number 1)")
    write_project(a.project, found[pick - 1])


if __name__ == "__main__":
    main()
