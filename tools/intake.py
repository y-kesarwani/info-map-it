#!/usr/bin/env python3
"""Read everything in a project's inbox/ and turn it into DRAFT pins and lists in data.json.

    python3 tools/intake.py PROJECT                      read new files in inbox/
    python3 tools/intake.py PROJECT --no-transcribe      skip speech to text (it is slow and uses the GPU)
    python3 tools/intake.py PROJECT --place FILE=LAT,LNG [--place FILE=DIGIPIN ...]
                                                         give a place by hand to a file on the "needs a place" list

What it does with each kind of file:
  photos     GPS, compass direction, time and phone model (exiftool) -> a draft pin with the photo.
             Photos taken within --merge metres of each other join one pin.
  videos     first GPS point (iPhone or Android) and time -> a draft pin; one frame is saved as its picture;
             the sound is turned into text with whisper (unless --no-transcribe).
  voice      audio files -> text in transcripts/.
  documents  pdf, docx, txt and others -> the "to read first" list. Read them BEFORE any research.
  no place   files with no location -> the "needs a place" list. Find the place by hand, then use --place.

Every new pin is a draft ("draft": true) with "how_sure" set and its "sources" listed. Nothing is uploaded.
Files already read are remembered in data.json ("intake_done") and skipped next time.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import die, distance, load_data, load_json, project_dir, save_json  # noqa: E402
import digipin  # noqa: E402

PHOTO = {".jpg", ".jpeg", ".png", ".heic", ".heif", ".tif", ".tiff"}
VIDEO = {".mp4", ".mov", ".m4v", ".3gp", ".mkv", ".avi"}
AUDIO = {".m4a", ".mp3", ".wav", ".aac", ".ogg", ".opus", ".amr", ".caf", ".aiff"}
DOCS = {".pdf", ".docx", ".doc", ".txt", ".md", ".pptx", ".ppt", ".xlsx", ".xls", ".csv", ".pages", ".key", ".numbers", ".rtf"}
WHATSAPP = re.compile(r"^(IMG|VID|AUD|PTT)-(\d{8})-WA\d+", re.I)
WHISPER_MODEL = Path.home() / ".cache" / "whisper-cpp" / "ggml-large-v3-turbo-q5_0.bin"


def slug(text):
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")[:40] or "file"


def exif_all(files):
    """One exiftool call for all files. Returns {path: tags} with numbers (-n)."""
    if not files:
        return {}
    if not shutil.which("exiftool"):
        die("exiftool is missing. Run: python3 tools/doctor.py --install")
    out = subprocess.run(["exiftool", "-j", "-n", "-api", "largefilesupport=1", *map(str, files)],
                         capture_output=True, text=True)
    try:
        rows = json.loads(out.stdout or "[]")
    except json.JSONDecodeError:
        rows = []
    return {Path(r["SourceFile"]).resolve(): r for r in rows}


def where_from(tags):
    """(lat, lng) from photo or video tags, or None."""
    lat, lng = tags.get("GPSLatitude"), tags.get("GPSLongitude")
    if isinstance(lat, (int, float)) and isinstance(lng, (int, float)):
        if tags.get("GPSLatitudeRef") in ("S", "s") and lat > 0:
            lat = -lat
        if tags.get("GPSLongitudeRef") in ("W", "w") and lng > 0:
            lng = -lng
        if not (lat == 0 and lng == 0):
            return float(lat), float(lng)
    # Videos: iPhone (Keys) and Android (the ©xyz tag) both show up as GPSCoordinates, like "12.0001 88.0002 5.1"
    # or ISO 6709 "+12.0001+088.0002+005.100/".
    for key in ("GPSCoordinates", "LocationInformation", "Location", "UserData:GPSCoordinates"):
        val = tags.get(key)
        if not isinstance(val, str):
            continue
        nums = re.findall(r"[+-]?\d+(?:\.\d+)?", val)
        if len(nums) >= 2:
            la, lo = float(nums[0]), float(nums[1])
            if -90 <= la <= 90 and -180 <= lo <= 180 and not (la == 0 and lo == 0):
                return la, lo
    return None


def time_from(tags, path):
    for key in ("DateTimeOriginal", "CreationDate", "CreateDate", "MediaCreateDate", "GPSDateTime"):
        val = tags.get(key)
        if isinstance(val, str) and val[:4].isdigit() and not val.startswith("0000"):
            return val.replace(":", "-", 2)[:19]
    m = WHATSAPP.match(path.name)
    if m:
        d = m.group(2)
        return f"{d[:4]}-{d[4:6]}-{d[6:]} (day only, from the file name)"
    return None


def device_from(tags):
    make, model = tags.get("Make") or "", tags.get("Model") or ""
    text = f"{make} {model}".strip() if model and make and not str(model).startswith(str(make)) else str(model or make)
    return text or None


def save_picture(src, dest):
    """Copy a photo into photos/ as a turned-upright JPEG, at most 1600 px. The copy has no EXIF (no GPS inside)."""
    if src.suffix.lower() in (".heic", ".heif"):
        subprocess.run(["sips", "-s", "format", "jpeg", "-Z", "1600", str(src), "--out", str(dest)],
                       check=True, capture_output=True)
        return
    from PIL import Image, ImageOps
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    im.thumbnail((1600, 1600))
    im.save(dest, "JPEG", quality=85)


def video_frame(src, dest):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "1", "-i", str(src), "-frames:v", "1",
                    "-vf", "scale='min(1600,iw)':-2", "-q:v", "3", str(dest)], check=False)
    if not dest.exists():   # very short video: take the first frame
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-frames:v", "1", "-q:v", "3", str(dest)], check=False)
    return dest.exists()


def transcribe(src, out_dir, language):
    """Speech to text with whisper-cpp. Returns the text file, or None."""
    if not shutil.which("whisper-cli") or not WHISPER_MODEL.exists():
        print("  (no whisper-cli or model: transcript skipped. See the setup skill.)")
        return None
    out_dir.mkdir(exist_ok=True)
    wav = out_dir / (src.stem + ".16k.wav")
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vn", "-ar", "16000", "-ac", "1", str(wav)])
    if r.returncode != 0 or not wav.exists():
        return None
    base = out_dir / src.stem
    cmd = ["whisper-cli", "-m", str(WHISPER_MODEL), "-f", str(wav), "-otxt", "-of", str(base), "-np"]
    if language and language != "auto":
        cmd += ["-l", language]
    subprocess.run(cmd, capture_output=True)
    wav.unlink()
    txt = base.with_suffix(".txt")
    return txt if txt.exists() else None


def new_pin(data, pid_base, name, lat, lng, how_sure, source):
    ids = {p["id"] for p in data["pins"]}
    pid, n = pid_base, 2
    while pid in ids:
        pid, n = f"{pid_base}_{n}", n + 1
    pin = {"id": pid, "name": name, "lat": round(lat, 7), "lng": round(lng, 7), "kind": "field",
           "how_sure": how_sure, "sources": [source], "draft": True, "note": "", "photos": []}
    data["pins"].append(pin)
    return pin


def near_draft(data, lat, lng, merge_m):
    best = None
    for p in data["pins"]:
        if p.get("draft") and p.get("kind") == "field":
            d = distance((lat, lng), (p["lat"], p["lng"]))
            if d <= merge_m and (best is None or d < best[0]):
                best = (d, p)
    return best[1] if best else None


def parse_place(text):
    if digipin.looks_like(text):
        return digipin.decode(text), "DIGIPIN " + text.upper()
    nums = re.findall(r"-?\d+(?:\.\d+)?", text)
    if len(nums) != 2:
        die(f"--place: cannot read a place from '{text}'. Use LAT,LNG or a DIGIPIN.")
    return (float(nums[0]), float(nums[1])), "typed in"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("--no-transcribe", action="store_true")
    ap.add_argument("--merge", type=float, default=10, help="photos this close (metres) join one pin (default 10)")
    ap.add_argument("--place", action="append", default=[], help="FILE=LAT,LNG or FILE=DIGIPIN")
    a = ap.parse_args()

    pdir = project_dir(a.project)
    project = load_json(pdir / "project.json")
    data = load_data(pdir)
    inbox, photos, trans = pdir / "inbox", pdir / "photos", pdir / "transcripts"
    photos.mkdir(exist_ok=True)
    today = datetime.now().strftime("%Y-%m-%d")
    done = set(data["intake_done"])
    by_hand = {}
    for item in a.place:
        if "=" not in item:
            die("--place needs FILE=LAT,LNG")
        f, p = item.split("=", 1)
        by_hand[Path(f).name] = parse_place(p)

    files = sorted(f for f in inbox.rglob("*") if f.is_file() and not f.name.startswith("."))
    key = lambda f: f"{f.relative_to(inbox)}|{f.stat().st_size}"
    todo = [f for f in files if key(f) not in done or f.name in by_hand]
    if not todo:
        print("Nothing new in inbox/.")
        return
    tags = exif_all([f for f in todo if f.suffix.lower() in PHOTO | VIDEO])
    counts = {"pins": 0, "photos joined": 0, "needs a place": 0, "documents": 0, "transcripts": 0, "skipped": 0}

    for f in todo:
        ext = f.suffix.lower()
        rel = str(f.relative_to(inbox))
        t = tags.get(f.resolve(), {})
        if ext in DOCS:
            if rel not in [d["file"] for d in data["to_read_first"]]:
                data["to_read_first"].append({"file": rel, "added": today, "read": False})
                counts["documents"] += 1
        elif ext in AUDIO:
            txt = None if a.no_transcribe else transcribe(f, trans, project.get("language", "en"))
            data["needs_a_place"].append({"file": rel, "kind": "voice note", "added": today,
                                          "transcript": str(txt.relative_to(pdir)) if txt else None,
                                          "why": "voice notes carry no location; read the transcript for the place"})
            counts["transcripts"] += 1 if txt else 0
        elif ext in PHOTO | VIDEO:
            is_video = ext in VIDEO
            pos = where_from(t)
            source = {"what": ("video" if is_video else "photo") + " EXIF", "file": rel, "date": today}
            how_sure = "likely"
            if f.name in by_hand:
                pos, how = by_hand[f.name]
                source = {"what": "placed by hand (" + how + ")", "file": rel, "date": today}
                how_sure = "not sure"
                data["needs_a_place"] = [n for n in data["needs_a_place"] if n["file"] != rel]
            when, device = time_from(t, f), device_from(t)
            if when:
                source["time"] = when
            if device:
                source["device"] = device
            txt = None
            if is_video and not a.no_transcribe:
                txt = transcribe(f, trans, project.get("language", "en"))
                counts["transcripts"] += 1 if txt else 0
            if not pos:
                wa = WHATSAPP.match(f.name)
                data["needs_a_place"].append({
                    "file": rel, "kind": "video" if is_video else "photo", "added": today, "time": when,
                    "transcript": str(txt.relative_to(pdir)) if txt else None,
                    "why": ("WhatsApp copy: location removed. Ask for it again sent as a document, or find the place by hand"
                            if wa else "no GPS inside the file")})
                counts["needs a place"] += 1
            else:
                pic = f"{slug(f.stem)}.jpg"
                ok = video_frame(f, photos / pic) if is_video else (save_picture(f, photos / pic) or True)
                photo = {"file": pic, "label": ("Frame from video " if is_video else "Photo ") + f.name}
                heading = t.get("GPSImgDirection")
                if isinstance(heading, (int, float)):
                    photo["heading"] = round(float(heading), 1)
                    photo["heading_ref"] = t.get("GPSImgDirectionRef", "")
                if when:
                    photo["time"] = when
                pin = None if f.name in by_hand else near_draft(data, pos[0], pos[1], a.merge)
                if pin:
                    pin["sources"].append(source)
                    counts["photos joined"] += 1
                else:
                    pin = new_pin(data, "p_" + slug(f.stem), f"Draft: {f.name}", pos[0], pos[1], how_sure, source)
                    counts["pins"] += 1
                if ok:
                    pin["photos"].append(photo)
                if txt:
                    pin.setdefault("transcripts", []).append(str(txt.relative_to(pdir)))
        else:
            counts["skipped"] += 1
            print(f"  skipped (unknown kind): {rel}")
        if key(f) not in done:
            data["intake_done"].append(key(f))
            done.add(key(f))

    save_json(pdir / "data.json", data)
    print("intake: " + ", ".join(f"{v} {k}" for k, v in counts.items() if v))
    if data["to_read_first"]:
        unread = [d["file"] for d in data["to_read_first"] if not d.get("read")]
        if unread:
            print("READ THESE FIRST, before any research:", ", ".join(unread))
    if data["needs_a_place"]:
        print(f"{len(data['needs_a_place'])} file(s) need a place (see data.json 'needs_a_place').")
    print("All new pins are DRAFTS. Next: check each place (check-place skill), then build the map.")


if __name__ == "__main__":
    main()
