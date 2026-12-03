#!/usr/bin/env python3
"""Build the Google Earth map of a project from its data.json and photos/.

    python3 tools/build_map.py PROJECT [--note "what changed"]
    python3 tools/build_map.py PROJECT --balloon PIN_ID      open one pin's pop-up (checking build, no backup)

Writes, in PROJECT/out/ (the names come from project.json "map_file"):
  <map_file>.kmz        the map with its photos inside
  <map_file>_live.kml   open this ONE file in Google Earth Pro. It reloads the map by itself every few seconds.

Every normal build that changed something saves a dated copy in PROJECT/backups/ and adds one line to
PROJECT/STEPS.md. The KML is checked (it must parse) before it is written.

Folders in the map:
  1. Places        checked pins (draft: false), coloured by how sure: green sure, yellow likely, red not sure
  2. Lines         roads, routes, walks
  3. Areas         rings and zones
  4. Drafts        pins not yet checked by the owner (draft: true). Kept apart from the main map.
"""
import argparse
import hashlib
import html
import re
import shutil
import sys
import xml.etree.ElementTree as ET
import zipfile
from collections import OrderedDict
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import compass, destination, die, load_data, load_json, map_name, project_dir  # noqa: E402

ICON = "http://maps.google.com/mapfiles/kml/"
SURE_ICON = {"sure": "paddle/grn-circle.png", "likely": "paddle/ylw-circle.png", "not sure": "paddle/red-circle.png"}
SURE_TEXT = {"sure": "Sure (checked from two sides)", "likely": "Likely (one good source)",
             "not sure": "Not sure (a guess, or sources disagree)"}
# KML colours are aabbggrr. Kinds not listed get the default.
LINE_STYLES = {"road": ("ffffffff", 4), "route": ("ffff3c1e", 5), "walk": ("ffff00ff", 5),
               "closed": ("e61400ff", 7), "diversion": ("e6ff9628", 7), "rail": ("ff00ffff", 4),
               "default": ("ff00a5ff", 4)}
AREA_STYLES = {"ring1": ("ff0000ff", 4, "220000ff"), "ring2": ("ff00ffff", 4, "0a00ffff"),
               "zone": ("ffff9900", 3, "15ff9900"), "default": ("ffffffff", 3, "10ffffff")}
STEPS_HEADER = """# Map steps and backups

Every time the map changes, a full copy is saved in `backups/` and one line is added below.

## How to get the map back

- **Google Earth Pro closed or crashed:** run `tools/earth/earth_start.sh PROJECT`.
- **Look at an older step:** open the `.kmz` inside that step's backup folder.
- **Go back to an older step:** copy that folder's `data.json` over `data.json`, then build the map again.

## Steps

"""


def esc(text):
    return html.escape(str(text), quote=False)


def coords(points):
    return " ".join(f"{lng:.7f},{lat:.7f},0" for lat, lng in points)


def look_at(lat, lng, rng):
    return (f"<LookAt><longitude>{lng:.7f}</longitude><latitude>{lat:.7f}</latitude><altitude>0</altitude>"
            f"<heading>0</heading><tilt>0</tilt><range>{rng:.0f}</range><altitudeMode>relativeToGround</altitudeMode></LookAt>")


def sure_of(item):
    s = item.get("how_sure", "not sure")
    return s if s in SURE_ICON else "not sure"


def sources_html(item):
    rows = []
    for s in item.get("sources", []):
        if isinstance(s, str):
            rows.append(esc(s))
        else:
            bits = [s.get("what", "")] + [f"{k}: {s[k]}" for k in ("file", "url", "time", "device", "date") if s.get(k)]
            rows.append(esc(" | ".join(b for b in bits if b)))
    return ("<p><b>Sources</b><br/>" + "<br/>".join(rows) + "</p>") if rows else "<p><i>No source written down yet.</i></p>"


def links_html(lat, lng):
    return (f'<p>Check this place: <a href="https://www.openstreetmap.org/?mlat={lat:.6f}&mlon={lng:.6f}#map=19/{lat:.6f}/{lng:.6f}">OpenStreetMap</a>'
            f' | <a href="https://www.google.com/maps/search/?api=1&query={lat:.6f},{lng:.6f}">Google Maps</a>'
            f' | <a href="https://www.google.com/maps/@?api=1&map_action=pano&viewpoint={lat:.6f},{lng:.6f}">Street View</a></p>')


def placemark_point(pin, style, body, balloon):
    show = "<gx:balloonVisibility>1</gx:balloonVisibility>" if balloon == pin["id"] else ""
    return (f'<Placemark id="{esc(pin["id"])}"><name>{esc(pin["name"])}</name>{show}<styleUrl>#{style}</styleUrl>'
            f"<description><![CDATA[{body}]]></description>"
            f'<Point><coordinates>{pin["lng"]:.7f},{pin["lat"]:.7f},0</coordinates></Point></Placemark>')


class Builder:
    def __init__(self, pdir):
        self.pdir = pdir
        self.project = load_json(pdir / "project.json")
        self.data = load_data(pdir)
        self.photos = pdir / "photos"
        self.out_dir = pdir / "out"
        self.stem = map_name(self.project)
        self.kmz = self.out_dir / f"{self.stem}.kmz"
        self.live = self.out_dir / f"{self.stem}_live.kml"
        self.used = []

    def photo_html(self, ph):
        if not (self.photos / ph["file"]).exists():
            die(f"Missing photo: {self.photos / ph['file']}")
        self.used.append(ph["file"])
        cap = esc(ph.get("label", ""))
        if "heading" in ph:
            cap += f"<br/>Camera facing {compass(ph['heading'])} (about {ph['heading']:.0f}&#176;)"
        return f'<p>{cap}</p><img src="photos/{esc(ph["file"])}" width="{ph.get("width", 520)}"/>'

    def pin_body(self, pin):
        s = sure_of(pin)
        body = f"<p><b>{esc(pin['name'])}</b><br/><i>{SURE_TEXT[s]}</i></p>"
        if pin.get("note"):
            body += f"<p>{esc(pin['note'])}</p>"
        if pin.get("draft"):
            body += "<p><i>Draft: the owner has not checked this pin yet.</i></p>"
        body += sources_html(pin)
        for ph in pin.get("photos", []):
            body += self.photo_html(ph)
        for t in pin.get("transcripts", []):
            body += f"<p>Speech in the video: see <code>{esc(t)}</code></p>"
        return body + links_html(pin["lat"], pin["lng"])

    def cones(self, pin):
        """A see-through wedge for each photo that knows its compass direction."""
        out = []
        for i, ph in enumerate(pin.get("photos", [])):
            if "heading" not in ph:
                continue
            brg, fov, reach = ph["heading"], ph.get("fov", 60), ph.get("reach", 60)
            steps = max(4, int(fov // 5))
            ring = [(pin["lat"], pin["lng"])] + [destination((pin["lat"], pin["lng"]), brg - fov / 2 + fov * k / steps, reach)
                                                 for k in range(steps + 1)] + [(pin["lat"], pin["lng"])]
            out.append(f"<Placemark><name>{esc(pin['id'])} view {i + 1}</name><styleUrl>#cone</styleUrl>"
                       f"<Polygon><tessellate>1</tessellate><outerBoundaryIs><LinearRing><coordinates>{coords(ring)}"
                       "</coordinates></LinearRing></outerBoundaryIs></Polygon></Placemark>")
        return out

    def pins_folder(self, name, pins, balloon, open_=True):
        k = [f"<Folder><name>{esc(name)}</name><open>{1 if open_ else 0}</open>"]
        groups = OrderedDict()
        for p in pins:
            groups.setdefault(p.get("group", ""), []).append(p)
        for group, items in groups.items():
            if group:
                k.append(f"<Folder><name>{esc(group)}</name>")
            for p in items:
                k.append(placemark_point(p, "pin_" + sure_of(p).replace(" ", "_"), self.pin_body(p), balloon))
                k.extend(self.cones(p))
            if group:
                k.append("</Folder>")
        k.append("</Folder>")
        return k

    def build(self, balloon=None):
        d, p = self.data, self.project
        k = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<kml xmlns="http://www.opengis.net/kml/2.2" xmlns:gx="http://www.google.com/kml/ext/2.2">',
             f"<Document><name>{esc(p['title'])}</name><open>1</open>",
             look_at(p["centre"][0], p["centre"][1], max(800, p.get("size_m", 2000) * 3))]
        for s, icon in SURE_ICON.items():
            k.append(f'<Style id="pin_{s.replace(" ", "_")}"><IconStyle><scale>1.1</scale><Icon><href>{ICON}{icon}</href></Icon>'
                     "</IconStyle><LabelStyle><scale>0.9</scale></LabelStyle></Style>")
        k.append('<Style id="cone"><LineStyle><color>ff00a5ff</color><width>2</width></LineStyle>'
                 "<PolyStyle><color>5500a5ff</color></PolyStyle></Style>")
        for kind, (color, width) in LINE_STYLES.items():
            k.append(f'<Style id="line_{kind}"><LineStyle><color>{color}</color><width>{width}</width></LineStyle></Style>')
        for kind, (color, width, fill) in AREA_STYLES.items():
            k.append(f'<Style id="area_{kind}"><LineStyle><color>{color}</color><width>{width}</width></LineStyle>'
                     f"<PolyStyle><color>{fill}</color></PolyStyle></Style>")

        checked = [x for x in d["pins"] if not x.get("draft")]
        drafts = [x for x in d["pins"] if x.get("draft")]
        k += self.pins_folder("1. Places", checked, balloon)

        def line_mark(ln):
            kind = ln.get("kind") if ln.get("kind") in LINE_STYLES else "default"
            name = ln["name"] + ("" if sure_of(ln) == "sure" else f" ({sure_of(ln)})")
            body = f"<p>{esc(ln.get('note', ''))}</p><p><i>{SURE_TEXT[sure_of(ln)]}</i></p>" + sources_html(ln)
            return (f"<Placemark><name>{esc(name)}</name><styleUrl>#line_{kind}</styleUrl>"
                    f"<description><![CDATA[{body}]]></description><LineString><tessellate>1</tessellate>"
                    f"<coordinates>{coords(ln['coords'])}</coordinates></LineString></Placemark>")

        def area_mark(ar):
            if ar.get("shape") == "circle":
                ring = [destination(tuple(ar["center"]), b, ar["radius"]) for b in range(0, 361, 6)]
            else:
                ring = [tuple(x) for x in ar["coords"]]
                if ring[0] != ring[-1]:
                    ring.append(ring[0])
            kind = ar.get("kind") if ar.get("kind") in AREA_STYLES else "default"
            body = f"<p>{esc(ar.get('note', ''))}</p><p><i>{SURE_TEXT[sure_of(ar)]}</i></p>" + sources_html(ar)
            return (f"<Placemark><name>{esc(ar['name'])}</name><styleUrl>#area_{kind}</styleUrl>"
                    f"<description><![CDATA[{body}]]></description><Polygon><tessellate>1</tessellate><outerBoundaryIs>"
                    f"<LinearRing><coordinates>{coords(ring)}</coordinates></LinearRing></outerBoundaryIs></Polygon></Placemark>")

        lines_ok = [x for x in d["lines"] if not x.get("draft")]
        lines_draft = [x for x in d["lines"] if x.get("draft")]
        areas_ok = [x for x in d["areas"] if not x.get("draft")]
        areas_draft = [x for x in d["areas"] if x.get("draft")]

        if lines_ok:
            k.append("<Folder><name>2. Lines</name><open>1</open>")
            k += [line_mark(x) for x in lines_ok]
            k.append("</Folder>")

        if areas_ok:
            k.append("<Folder><name>3. Areas</name><open>1</open>")
            k += [area_mark(x) for x in areas_ok]
            k.append("</Folder>")

        if drafts or lines_draft or areas_draft:
            # Drafts are kept apart and closed. Draft lines and areas start hidden so they do not crowd the map.
            k.append("<Folder><name>4. Drafts (not checked yet)</name><open>0</open>")
            if drafts:
                k += self.pins_folder("Draft places", drafts, balloon, open_=False)
            if lines_draft:
                k.append("<Folder><name>Draft lines</name><visibility>0</visibility>")
                k += [line_mark(x).replace("<Placemark>", "<Placemark><visibility>0</visibility>", 1) for x in lines_draft]
                k.append("</Folder>")
            if areas_draft:
                k.append("<Folder><name>Draft areas</name><visibility>0</visibility>")
                k += [area_mark(x).replace("<Placemark>", "<Placemark><visibility>0</visibility>", 1) for x in areas_draft]
                k.append("</Folder>")
            k.append("</Folder>")
        k.append("</Document></kml>")
        doc = "\n".join(k)
        try:
            ET.fromstring(doc.encode("utf-8"))
        except ET.ParseError as e:
            die(f"The map's KML does not parse, nothing written: {e}")

        self.out_dir.mkdir(exist_ok=True)
        with zipfile.ZipFile(self.kmz, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("doc.kml", doc)
            for name in sorted(set(self.used)):
                z.write(self.photos / name, f"photos/{name}")
        self.live.write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n<kml xmlns="http://www.opengis.net/kml/2.2">\n'
            f"<NetworkLink><name>{esc(p['title'])} (live)</name><open>1</open>"
            f"<Link><href>{esc(self.kmz.name)}</href><refreshMode>onInterval</refreshMode>"
            f"<refreshInterval>{int(p.get('refresh_seconds', 5))}</refreshInterval></Link></NetworkLink>\n</kml>\n",
            encoding="utf-8")
        print(f"wrote {self.kmz} ({self.kmz.stat().st_size // 1024} KB): {len(checked)} place(s), {len(drafts)} draft(s), "
              f"{len(d['lines'])} line(s), {len(d['areas'])} area(s), {len(set(self.used))} photo(s)")
        print(f"open in Google Earth Pro (once): {self.live}")

    def fingerprint(self):
        h = hashlib.sha256((self.pdir / "data.json").read_bytes())
        for ph in sorted(self.photos.iterdir()) if self.photos.exists() else []:
            if ph.is_file() and not ph.name.startswith("."):
                h.update(ph.name.encode() + str(ph.stat().st_size).encode())
        return h.hexdigest()

    def backup(self, note=None):
        backups, steps = self.pdir / "backups", self.pdir / "STEPS.md"
        backups.mkdir(exist_ok=True)
        mark = self.fingerprint()
        done = sorted(x for x in backups.iterdir() if x.is_dir())
        last = (done[-1] / "fingerprint.txt").read_text().strip() if done and (done[-1] / "fingerprint.txt").exists() else None
        if mark == last and not note:
            print("backup: nothing changed since the last backup")
            return
        now = datetime.now()
        dest = backups / now.strftime("%Y-%m-%d_%H%M%S")
        n = 2
        while dest.exists():
            dest = backups / (now.strftime("%Y-%m-%d_%H%M%S") + f"_{n}")
            n += 1
        dest.mkdir()
        shutil.copy2(self.pdir / "data.json", dest / "data.json")
        shutil.copy2(self.kmz, dest / self.kmz.name)
        (dest / "fingerprint.txt").write_text(mark + "\n")
        if not steps.exists():
            steps.write_text(STEPS_HEADER, encoding="utf-8")
        number = sum(1 for line in steps.read_text(encoding="utf-8").splitlines() if line.startswith("- **Step ")) + 1
        with steps.open("a", encoding="utf-8") as f:
            f.write(f"- **Step {number}** ({now:%Y-%m-%d %H:%M}): {note or 'Map changed (no note given).'} "
                    f"Backup: `backups/{dest.name}/`\n")
        print(f"backup: step {number} saved in {dest.relative_to(self.pdir)}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("--balloon", help="id of the pin whose pop-up should open on reload")
    ap.add_argument("--note", help="one line saying what changed, for STEPS.md")
    a = ap.parse_args()
    b = Builder(project_dir(a.project))
    b.build(balloon=a.balloon)
    if a.balloon:
        print("backup: skipped (checking build). Build again without --balloon afterwards.")
    else:
        b.backup(a.note)


if __name__ == "__main__":
    main()
