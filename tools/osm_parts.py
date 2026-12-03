#!/usr/bin/env python3
"""Pull the parts of a place from OpenStreetMap into a project's map, as drafts.

    python3 tools/osm_parts.py PROJECT
    python3 tools/osm_parts.py PROJECT --extra police,hospital,fire_station,helipad

Looks inside the project's boundary (project.json "boundary", made by find_place.py), or, without one,
inside the circle "centre" + "size_m". Finds:
  Entries    gates and entrances (entrance=*, barrier=gate or lift_gate)
  Buildings  buildings that have a name
  Sports     pitches, courts, tracks, stadiums, sports centres (with their sport)
  Parking    car parks and their entrances (capacity, fee and access copied when OpenStreetMap has them)
  Roads      main roads, and named paths and footways (as lines)
  Airspace   helipads
--extra adds things around the place too, within 3 km of its edge: each word is looked for as an
amenity=, emergency= or aeroway= value (police, hospital, fire_station, clinic, helipad, ...).
The nearest 3 of each are kept (--keep N to change), with their distance.

Everything is written to data.json as a DRAFT with how_sure "likely" and the OpenStreetMap source, so it
stays in the map's Drafts folder until a person checks it. Car parks and sports grounds also get their outline
as an area (kind "zone"). Ids come from OpenStreetMap (p_osm_way_123), so running it again updates the
drafts instead of adding them twice. Pins a person has already checked (draft: false) are never changed.
Numbers such as parking capacity are copied only when OpenStreetMap has them; nothing is guessed.

Uses the Overpass service (overpass-api.de, with overpass.kumi.systems as a spare): one question for the
parts, one for --extra. It waits and asks again when the service is busy.
"""
import argparse
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, OrderedDict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import bearing, compass, destination, die, distance, load_data, load_json, project_dir, save_json  # noqa: E402
from find_place import UA, centre_of, osm_source, point_in, upsert  # noqa: E402

SERVERS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"]
RING_M = 3000             # how far around the place --extra looks
MAX_POLY = 150            # points of the boundary sent to Overpass
KEEP_TAGS = ("name", "name:en", "entrance", "barrier", "access", "building", "building:levels", "height", "amenity",
             "parking", "capacity", "capacity:disabled", "fee", "leisure", "sport", "surface", "aeroway", "highway",
             "operator", "opening_hours", "emergency", "healthcare", "ref", "lanes", "oneway")
MAIN_ROADS = "motorway|trunk|primary|secondary|tertiary|unclassified|residential|living_street|pedestrian"
SMALL_WAYS = "service|footway|path|cycleway|track|steps"      # only when they have a name
WALK_KINDS = {"footway", "path", "pedestrian", "steps", "cycleway"}
HELP_WORDS = {"police", "hospital", "fire_station", "clinic", "doctors", "ambulance_station", "pharmacy",
              "assembly_point", "defibrillator", "first_aid", "emergency_ward_entrance"}
AIR_WORDS = {"helipad", "heliport", "aerodrome", "airstrip"}


# ---- asking Overpass ----

def overpass(query):
    body = urllib.parse.urlencode({"data": query}).encode()
    last = ""
    for url in SERVERS:
        for attempt in range(3):
            req = urllib.request.Request(url, data=body, headers={"User-Agent": UA})
            try:
                with urllib.request.urlopen(req, timeout=90) as r:
                    return json.loads(r.read().decode("utf-8"))
            except urllib.error.HTTPError as e:
                last = f"{url}: HTTP {e.code}"
                if e.code not in (429, 502, 503, 504):
                    break
                wait = int(e.headers.get("Retry-After") or 0) or 15 * (attempt + 1)
            except Exception as e:  # noqa: BLE001
                last = f"{url}: {e}"
                wait = 10
            if attempt == 2:
                break
            print(f"  Overpass busy or slow ({last}); waiting {wait} s ...")
            time.sleep(wait)
        if url != SERVERS[-1]:
            print("  trying the spare Overpass server ...")
    die(f"OpenStreetMap (Overpass) did not answer: {last}. Try again in a few minutes.")


def area_filter(project):
    """The Overpass filter for 'inside the place', and a box around it (south, west, north, east)."""
    ring = project.get("boundary")
    if ring and len(ring) >= 3:
        step = max(1, -(-len(ring) // MAX_POLY))
        pts = ring[::step]
        flt = 'poly:"' + " ".join(f"{p[0]:.6f} {p[1]:.6f}" for p in pts) + '"'
        lats, lngs = [p[0] for p in ring], [p[1] for p in ring]
        box = (min(lats), min(lngs), max(lats), max(lngs))
        return flt, box, ring
    c, r = project["centre"], float(project.get("size_m", 1000))
    s, n = destination(c, 180, r)[0], destination(c, 0, r)[0]
    w, e = destination(c, 270, r)[1], destination(c, 90, r)[1]
    return f"around:{r:.0f},{c[0]:.6f},{c[1]:.6f}", (s, w, n, e), None


def grow_box(box, m=60):
    s, w, n, e = box
    return (destination((s, w), 180, m)[0], destination((s, w), 270, m)[1],
            destination((n, e), 0, m)[0], destination((n, e), 90, m)[1])


# ---- shapes of OpenStreetMap things ----

def latlngs(geom):
    return [[round(g["lat"], 7), round(g["lon"], 7)] for g in geom or [] if g]


def outline(el):
    """Closed outline [[lat, lng], ...] of a way or multipolygon, or None."""
    if el["type"] == "way":
        pts = latlngs(el.get("geometry"))
        return pts[:-1] if len(pts) >= 4 and pts[0] == pts[-1] else None
    if el["type"] == "relation":
        outers = [latlngs(m.get("geometry")) for m in el.get("members", []) if m.get("role") == "outer" and m.get("geometry")]
        closed = [p[:-1] for p in outers if len(p) >= 4 and p[0] == p[-1]]
        if closed:
            return max(closed, key=len)
        ring = join_ways(outers)
        return ring[:-1] if ring and ring[0] == ring[-1] else None
    return None


def join_ways(parts):
    """Join open outer ways end to end into one ring (simple cases only)."""
    parts = [p for p in parts if len(p) >= 2]
    if not parts:
        return None
    ring, rest = list(parts[0]), parts[1:]
    while rest:
        for i, p in enumerate(rest):
            if p[0] == ring[-1]:
                ring += p[1:]
            elif p[-1] == ring[-1]:
                ring += p[::-1][1:]
            else:
                continue
            rest.pop(i)
            break
        else:
            return None
    return ring


def where_is(el):
    """One (lat, lng) for any element."""
    if el["type"] == "node":
        return [round(el["lat"], 7), round(el["lon"], 7)]
    if "center" in el:
        return [round(el["center"]["lat"], 7), round(el["center"]["lon"], 7)]
    ring = outline(el)
    if ring and len(ring) >= 3:
        c = centre_of(ring)
        return [round(c[0], 7), round(c[1], 7)]
    pts = latlngs(el.get("geometry"))
    if pts:
        return pts[len(pts) // 2]
    b = el.get("bounds")
    if b:
        return [round((b["minlat"] + b["maxlat"]) / 2, 7), round((b["minlon"] + b["maxlon"]) / 2, 7)]
    return None


# ---- what each thing is ----

def group_of(t):
    if t.get("aeroway") in ("helipad", "heliport"):
        return "Airspace"
    if "entrance" in t or t.get("barrier") in ("gate", "lift_gate"):
        return "Entries"
    if t.get("amenity") in ("parking", "parking_entrance"):
        return "Parking"
    if t.get("leisure") in ("pitch", "sports_centre", "stadium", "track"):
        return "Sports"
    if "highway" in t:
        return "Roads"
    if "building" in t and (t.get("name") or t.get("name:en")):
        return "Buildings"
    return None


def nice(word):
    return str(word).replace("_", " ").replace(";", ", ")


def name_of(t, group):
    n = t.get("name:en") or t.get("name")
    if n:
        return n
    if group == "Entries":
        if t.get("barrier") == "lift_gate":
            return "Lift gate (barrier arm)"
        if t.get("barrier") == "gate":
            return "Gate"
        e = t.get("entrance", "yes")
        return "Entrance" if e == "yes" else f"Entrance ({nice(e)})"
    if group == "Parking":
        if t.get("amenity") == "parking_entrance":
            return "Parking entrance"
        kind = t.get("parking")
        return f"Parking ({nice(kind)})" if kind and kind != "surface" else "Parking"
    if group == "Sports":
        place = nice(t.get("leisure", "pitch"))
        return f"{nice(t['sport']).capitalize()} {place}" if t.get("sport") else place.capitalize()
    if group == "Airspace":
        return "Helipad"
    if group == "Roads":
        return nice(t.get("highway", "road")).capitalize() + " (no name)"
    return nice(t.get("amenity") or t.get("emergency") or t.get("aeroway") or "place").capitalize() + " (no name in OpenStreetMap)"


def note_of(t, group):
    bits = []
    if group == "Parking":
        bits.append(f"Capacity: {t['capacity']} (OpenStreetMap tag)." if t.get("capacity")
                    else "Capacity: not in OpenStreetMap. Do not guess; count or ask.")
        if t.get("capacity:disabled"):
            bits.append(f"Disabled places: {t['capacity:disabled']}.")
        if t.get("fee"):
            bits.append(f"Fee: {t['fee']}.")
        if t.get("access"):
            bits.append(f"Access: {t['access']}.")
    if group == "Sports" and t.get("sport"):
        bits.append(f"Sport: {nice(t['sport'])}." + (f" Surface: {nice(t['surface'])}." if t.get("surface") else ""))
    if group == "Entries" and t.get("access"):
        bits.append(f"Access: {t['access']}.")
    if group == "Buildings" and t.get("building:levels"):
        bits.append(f"Floors: {t['building:levels']} (OpenStreetMap tag).")
    if t.get("operator"):
        bits.append(f"Run by: {t['operator']}.")
    bits.append("From OpenStreetMap; not checked on the ground yet.")
    return " ".join(bits)


def keep_tags(t):
    return {k: t[k] for k in KEEP_TAGS if k in t}


def ref_of(el):
    return f"{el['type']}/{el['id']}"


# ---- the two questions ----

def core_query(flt, box):
    b = "({:.6f},{:.6f},{:.6f},{:.6f})".format(*grow_box(box))
    return f"""[out:json][timeout:60];
(
  nwr["entrance"]({flt});
  nwr["barrier"~"^(gate|lift_gate)$"]({flt});
  nwr["building"]["name"]({flt});
  nwr["leisure"~"^(pitch|sports_centre|stadium|track)$"]({flt});
  nwr["amenity"~"^(parking|parking_entrance)$"]({flt});
  way["highway"~"^({MAIN_ROADS})$"]({flt});
  way["highway"~"^({SMALL_WAYS})$"]["name"]({flt});
  nwr["aeroway"~"^(helipad|heliport)$"]({flt});
);
out geom{b};"""


def extra_query(words, centre, radius):
    rx = "^(" + "|".join(words) + ")$"
    a = f"around:{radius:.0f},{centre[0]:.6f},{centre[1]:.6f}"
    return f"""[out:json][timeout:60];
(
  nwr["amenity"~"{rx}"]({a});
  nwr["emergency"~"{rx}"]({a});
  nwr["aeroway"~"{rx}"]({a});
);
out center tags;"""


def base_item(el, group, name, prefix):
    return {"id": f"{prefix}_osm_{el['type']}_{el['id']}", "name": name, "kind": "osm", "group": group, "how_sure": "likely", "draft": True,
            "sources": [osm_source(ref_of(el))], "osm_tags": keep_tags(el.get("tags", {}))}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("--extra", default="", help="comma list, for example police,hospital,fire_station,helipad")
    ap.add_argument("--keep", type=int, default=3, help="with --extra: how many of each to keep (nearest first)")
    a = ap.parse_args()
    pdir = project_dir(a.project)
    project = load_json(pdir / "project.json")
    data = load_data(pdir)
    flt, box, ring = area_filter(project)
    print(f"Looking inside {'the boundary' if ring else 'a circle of %.0f m' % float(project.get('size_m', 1000))} "
          f"of {project.get('title', project['name'])} ...")

    counts = OrderedDict()

    def tally(group, state):
        counts.setdefault(group, Counter())[state] += 1

    found = overpass(core_query(flt, box)).get("elements", [])
    seen = set()
    for el in found:
        t = el.get("tags", {})
        group = group_of(t)
        if not group or ref_of(el) in seen:
            continue
        seen.add(ref_of(el))
        name = name_of(t, group)
        if group == "Roads":
            pts = latlngs(el.get("geometry"))
            if len(pts) < 2:
                continue
            line = base_item(el, group, name, "l")
            line.update({"coords": pts,
                         "kind": "walk" if t.get("highway") in WALK_KINDS else "road",
                         "note": note_of(t, group)})
            tally(group, upsert(data["lines"], line))
            continue
        at = where_is(el)
        if not at:
            continue
        pin = base_item(el, group, name, "p")
        pin.update({"lat": at[0], "lng": at[1], "note": note_of(t, group)})
        tally(group, upsert(data["pins"], pin))
        shape = outline(el)
        if group in ("Parking", "Sports") and shape and len(shape) >= 3:
            ar = base_item(el, group, name, "a")
            ar.update({"kind": "zone", "coords": shape})
            upsert(data["areas"], ar)
            counts[group]["outlines"] += 1

    words = [w.strip().lower() for w in a.extra.split(",") if w.strip()]
    bad = [w for w in words if not all(c.isalnum() or c == "_" for c in w)]
    if bad:
        sys.exit(f"--extra takes plain words like police,hospital,helipad (not: {', '.join(bad)})")
    if words:
        centre = project["centre"]
        reach = float(project.get("size_m", 1000)) + RING_M
        print(f"Looking for {', '.join(words)} within {reach / 1000:.1f} km of the centre ...")
        if found:
            time.sleep(2)               # be gentle: a short pause between the two questions
        near = overpass(extra_query(words, centre, reach)).get("elements", [])
        for w in words:
            hits = []
            for el in near:
                t = el.get("tags", {})
                if w not in (t.get("amenity"), t.get("emergency"), t.get("aeroway")):
                    continue
                at = where_is(el)
                if at:
                    hits.append((distance(centre, at), at, el))
            hits.sort(key=lambda h: h[0])
            group = "Airspace" if w in AIR_WORDS else "Nearby help" if w in HELP_WORDS else "Nearby"
            if not hits:
                counts.setdefault(group, Counter())[f"no {w} found"] += 1
            for d, at, el in hits[:a.keep]:
                t = el.get("tags", {})
                inside = ring and point_in(at, ring)
                where = "inside the place" if inside else \
                    f"about {d / 1000:.1f} km {compass(bearing(centre, at))} of the centre (straight line)"
                pin = base_item(el, group, name_of(t, group if group == "Airspace" else ""), "p")
                pin.update({"lat": at[0], "lng": at[1],
                            "distance_m": round(d), "note": f"{nice(w).capitalize()}, {where}. " + note_of(t, group)})
                tally(group, upsert(data["pins"], pin))

    save_json(pdir / "data.json", data)
    print("Written to data.json as drafts (how_sure: likely):")
    if not counts:
        print("  nothing found. Is the boundary right? Try a bigger size_m in project.json.")
    for group, c in counts.items():
        parts = ", ".join(f"{n} {k}" for k, n in c.items())
        print(f"  {group:12} {parts}")
    print(f"Next: python3 tools/build_map.py {a.project} --note \"parts from OpenStreetMap\"   (they show under Drafts)")


if __name__ == "__main__":
    main()
