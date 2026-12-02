"""Shared helpers for the info-map-it tools. Python 3.9 or newer, standard library only.

A project is a folder, usually projects/<name>/, that holds:
  project.json   what the project is (name, area, dates, how sensitive, file names)
  data.json      the map: pins, lines, areas, facts, and the lists made by intake
  inbox/         field material as it came in (photos, videos, voice notes, documents)
  photos/        pictures used on the map and in videos
  videos/        one chapter list per video (<video>.json)
  out/           the finished map (KMZ + live KML) and finished videos
  build/<video>/ working files for one video (voice, timeline, stills)
"""
import json
import math
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
EARTH_R = 6371000.0
HOW_SURE = ("sure", "likely", "not sure")


def die(msg, code=1):
    print(msg, file=sys.stderr)
    sys.exit(code)


def project_dir(arg):
    """Accept a project name (projects/<name>) or a path to a project folder."""
    p = Path(arg)
    if not (p / "project.json").exists():
        p = REPO / "projects" / arg
    if not (p / "project.json").exists():
        die(f"No project found at '{arg}'. Make one with the new-project skill (tools/new_project.py).")
    return p.resolve()


def load_json(path, default=None):
    path = Path(path)
    if not path.exists():
        if default is not None:
            return default
        die(f"Missing file: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path, data):
    Path(path).write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def empty_data():
    return {"pins": [], "lines": [], "areas": [], "facts": [],
            "needs_a_place": [], "to_read_first": [], "intake_done": []}


def load_data(pdir):
    data = load_json(Path(pdir) / "data.json", empty_data())
    for k, v in empty_data().items():
        data.setdefault(k, v)
    return data


def map_name(project):
    """Output file stem for the map, from project.json (never hard-coded)."""
    return project.get("map_file") or (project["name"] + "_map")


# ---- geometry ----

def distance(a, b):
    """Metres between two (lat, lng) points."""
    la1, la2 = math.radians(a[0]), math.radians(b[0])
    dla, dlo = la2 - la1, math.radians(b[1] - a[1])
    h = math.sin(dla / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin(dlo / 2) ** 2
    return 2 * EARTH_R * math.asin(math.sqrt(h))


def bearing(a, b):
    la1, la2 = math.radians(a[0]), math.radians(b[0])
    dlo = math.radians(b[1] - a[1])
    y = math.sin(dlo) * math.cos(la2)
    x = math.cos(la1) * math.sin(la2) - math.sin(la1) * math.cos(la2) * math.cos(dlo)
    return (math.degrees(math.atan2(y, x)) + 360) % 360


def destination(a, brg, dist):
    """Point reached from a (lat, lng) going dist metres on compass bearing brg."""
    la1, lo1, b, d = math.radians(a[0]), math.radians(a[1]), math.radians(brg), dist / EARTH_R
    la2 = math.asin(math.sin(la1) * math.cos(d) + math.cos(la1) * math.sin(d) * math.cos(b))
    lo2 = lo1 + math.atan2(math.sin(b) * math.sin(d) * math.cos(la1), math.cos(d) - math.sin(la1) * math.sin(la2))
    return math.degrees(la2), math.degrees(lo2)


def compass(brg):
    names = ["north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west"]
    return names[int((brg + 22.5) // 45) % 8]


def env_flag(name):
    return os.environ.get(name, "").lower() in ("1", "yes", "true")
