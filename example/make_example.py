#!/usr/bin/env python3
"""Make the MADE-UP example project "saltmere" and run it through the kit, end to end.

    python3 example/make_example.py            make projects/example-saltmere and run intake + map
    python3 example/make_example.py --fresh    start again (moves the old copy to projects/.old/, never deletes)

Saltmere is not a real town. Its "position" is open sea, so the satellite pictures show only water.
Every photo is a drawing made by this script, with location, compass direction, time and a phone
model written into it with exiftool, the same way a real phone does it.

Steps it runs (the same steps a real project goes through):
  1. tools/new_project.py                     the project folder
  2. drawings, one video, one voice note and one document into inbox/
  3. tools/intake.py --no-transcribe          draft pins from the photos and video
  4. tools/intake.py --place FILE=DIGIPIN     a WhatsApp copy (no location) placed by hand
  5. example/extra.json                       what the "owner check" adds: names, how sure, lines, areas, facts
  6. example/videos/*.json                    two short videos, as chapter lists
  7. tools/build_map.py                       the map
"""
import json
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(REPO / "tools"))
import digipin  # noqa: E402

NAME = "example-saltmere"
PDIR = REPO / "projects" / NAME
CENTRE = (12.0000, 88.0000)          # open sea: a made-up spot

# file, lat, lng, compass direction, time, what to draw
SHOTS = [
    ("harbour_gate.jpg", 12.00000, 88.00000, 90, "2027:01:09 07:05:10", "gate"),
    ("clock_square.jpg", 12.00300, 88.00120, 180, "2027:01:09 07:30:44", "tower"),
    ("north_bridge.jpg", 12.00620, 88.00050, 0, "2027:01:09 07:52:03", "bridge"),
    ("lighthouse.jpg", 11.99780, 88.00410, 135, "2027:01:09 08:31:15", "lighthouse"),
    ("lighthouse_2.jpg", 11.99784, 88.00414, 300, "2027:01:09 08:32:01", "lighthouse"),
]
WHATSAPP = "IMG-20270109-WA0001.jpg"      # a "normal" WhatsApp copy: no location inside
SCHOOL = (12.00450, 87.99900)
VIDEO = ("market_walk.mp4", 12.00180, 87.99850, "2027:01:09 08:10:00+05:30")


def run(*cmd):
    print("$", " ".join(str(c) for c in cmd))
    subprocess.run([str(c) for c in cmd], check=True)


def draw(kind, path, caption):
    from PIL import Image, ImageDraw, ImageFont
    w, h = 1600, 1200
    im = Image.new("RGB", (w, h), (135, 190, 235))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 760, w, h], fill=(120, 120, 110))                 # ground
    d.rectangle([0, 700, w, 780], fill=(60, 110, 170))                # water line
    if kind == "gate":
        d.rectangle([450, 300, 560, 780], fill=(90, 70, 50)); d.rectangle([1040, 300, 1150, 780], fill=(90, 70, 50))
        d.rectangle([450, 260, 1150, 340], fill=(110, 85, 60))
    elif kind == "tower":
        d.rectangle([700, 180, 900, 780], fill=(170, 150, 120)); d.ellipse([730, 240, 870, 380], fill="white", outline="black", width=6)
        d.line([800, 310, 800, 260], fill="black", width=6); d.line([800, 310, 840, 320], fill="black", width=6)
    elif kind == "bridge":
        d.arc([200, 520, 1400, 1100], 180, 360, fill=(80, 80, 80), width=40); d.rectangle([150, 640, 1450, 680], fill=(70, 70, 70))
    elif kind == "lighthouse":
        d.polygon([(720, 780), (880, 780), (840, 220), (760, 220)], fill="white")
        for y in (330, 480, 630):
            d.rectangle([740, y, 860, y + 50], fill=(200, 40, 40))
        d.rectangle([750, 160, 850, 220], fill=(250, 220, 90))
    elif kind == "school":
        d.rectangle([400, 420, 1200, 780], fill=(200, 170, 120)); d.polygon([(380, 420), (800, 250), (1220, 420)], fill=(150, 60, 50))
        for x in (480, 680, 880, 1080):
            d.rectangle([x, 520, x + 80, 600], fill=(90, 140, 190))
    elif kind == "market":
        for i, x in enumerate(range(200, 1400, 300)):
            d.rectangle([x, 560, x + 220, 780], fill=[(220, 90, 60), (60, 160, 90), (230, 190, 60), (90, 110, 200)][i % 4])
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 54)
    except OSError:
        font = ImageFont.load_default()
    d.rectangle([0, 0, w, 90], fill=(20, 20, 20))
    d.text((30, 15), "SAMPLE DRAWING - made-up place: " + caption, fill="white", font=font)
    im.save(path, "JPEG", quality=88)


def exif_photo(path, lat, lng, heading, when):
    run("exiftool", "-q", "-overwrite_original",
        f"-GPSLatitude={abs(lat)}", f"-GPSLatitudeRef={'N' if lat >= 0 else 'S'}",
        f"-GPSLongitude={abs(lng)}", f"-GPSLongitudeRef={'E' if lng >= 0 else 'W'}",
        f"-GPSImgDirection={heading}", "-GPSImgDirectionRef=T",
        f"-DateTimeOriginal={when}", "-Make=SamplePhone", "-Model=SamplePhone 1", str(path))


def main():
    fresh = "--fresh" in sys.argv
    if PDIR.exists():
        if not fresh:
            print(f"{PDIR} exists. Use --fresh to make it again (the old copy is moved, not deleted).")
            return
        old = REPO / "projects" / ".old"
        old.mkdir(exist_ok=True)
        PDIR.rename(old / f"{NAME}_{datetime.now():%Y%m%d_%H%M%S}")
    py = sys.executable
    run(py, REPO / "tools/new_project.py", "--name", NAME, "--title", "Saltmere (made-up example)",
        "--centre", f"{CENTRE[0]},{CENTRE[1]}", "--size", "600", "--from", "2027-01-09", "--to", "2027-01-09",
        "--sensitive", "normal", "--language", "en")
    inbox = PDIR / "inbox"

    # 2. field material
    for f, lat, lng, heading, when, kind in SHOTS:
        draw(kind, inbox / f, f.split(".")[0].replace("_", " "))
        exif_photo(inbox / f, lat, lng, heading, when)
    draw("school", inbox / WHATSAPP, "school (sent as a normal WhatsApp photo)")
    frame = inbox / "_market.jpg"
    draw("market", frame, "fish market")
    voice = PDIR / "_voice.aiff"
    run("say", "-o", voice, "The fish market opens before sunrise. The boats come in at the harbour gate.")
    vf, vlat, vlng, vwhen = VIDEO
    run("ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", frame, "-i", voice, "-t", "5", "-vf", "scale=1280:-2",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", inbox / vf)
    run("exiftool", "-q", "-overwrite_original", f"-Keys:GPSCoordinates={vlat}, {vlng}, 3",
        f"-Keys:CreationDate={vwhen}", "-Keys:Model=SamplePhone 1", inbox / vf)
    run("ffmpeg", "-v", "error", "-y", "-i", voice, "-c:a", "aac", inbox / "voice_note_1.m4a")
    frame.unlink()
    voice.unlink()
    (inbox / "team_briefing.txt").write_text(
        "Team briefing (made up).\nSaltmere has one harbour gate, a clock square and a north bridge.\n"
        "The school is somewhere west of the square; nobody has a photo with a location.\n", encoding="utf-8")

    # 3 and 4. intake, then place the WhatsApp copy by hand with a DIGIPIN
    run(py, REPO / "tools/intake.py", NAME, "--no-transcribe")
    code = digipin.encode(*SCHOOL)
    run(py, REPO / "tools/intake.py", NAME, "--no-transcribe", "--place", f"{WHATSAPP}={code}")

    # 5. the owner check
    data = json.loads((PDIR / "data.json").read_text(encoding="utf-8"))
    extra = json.loads((HERE / "extra.json").read_text(encoding="utf-8"))
    pins = {p["id"]: p for p in data["pins"]}
    for pid, change in extra["pins"].items():
        if pid not in pins:
            sys.exit(f"example: expected a pin {pid} from intake, but it is missing")
        if "add_source" in change:
            pins[pid]["sources"].append(change.pop("add_source"))
        pins[pid].update(change)
    for key in ("lines", "areas", "facts"):
        data[key] = extra[key]
    for d in data["to_read_first"]:
        d["read"] = True
    (PDIR / "data.json").write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    # 6. two short videos (and one broken on purpose, kept apart)
    for f in (HERE / "videos").glob("*.json"):
        shutil.copy2(f, PDIR / "videos" / f.name)

    # 7. the map
    run(py, REPO / "tools/build_map.py", NAME, "--note", "Example: first map after the owner check")
    print("\nDone. Try next:")
    print(f"  python3 tools/check_repeats.py {NAME}")
    print(f"  python3 tools/make_story.py {NAME} 1_the_town")
    print(f"  open {PDIR / 'out' / (NAME + '_map_live.kml')}   (in Google Earth Pro)")


if __name__ == "__main__":
    main()
