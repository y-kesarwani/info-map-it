#!/usr/bin/env python3
"""Start a new project folder in projects/<name>/.

    python3 tools/new_project.py --name riverside --title "Riverside market survey" \
        --centre 12.0005,88.0010 --size 1500 --from 2027-01-10 --to 2027-01-12 \
        --sensitive high --language en

--centre takes "lat,lng" or a DIGIPIN (India only). --size is the area's radius in metres.
--sensitive high: nothing leaves this laptop (default). normal: same rules, fewer reminders.
--language: the language people speak in the videos and voice notes (en, hi, ...; "auto" to guess).

Writes project.json, an empty data.json, inbox/, photos/, videos/, out/ and STATUS.md.
Never overwrites an existing project.
"""
import argparse
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import REPO, die, empty_data, save_json  # noqa: E402
import digipin  # noqa: E402

STATUS = """# {title}: status

## Now
- Project started {today}. Nothing in the inbox yet.

## Next
- Put field material in `inbox/`, then run the intake step.

## Open questions for the owner
- (none yet)

## Log
- {today} {time}: project folder made.
"""


def parse_centre(text):
    if digipin.looks_like(text):
        return list(digipin.decode(text)), "DIGIPIN " + text.upper()
    m = re.match(r"^\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*$", text)
    if not m:
        die("--centre must be 'lat,lng' (for example 12.0005,88.0010) or a DIGIPIN")
    return [float(m.group(1)), float(m.group(2))], "typed in"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--name", required=True, help="short folder name: letters, digits, dashes")
    ap.add_argument("--title", required=True)
    ap.add_argument("--centre", required=True)
    ap.add_argument("--size", type=float, default=2000, help="radius of the area in metres")
    ap.add_argument("--from", dest="date_from", default="")
    ap.add_argument("--to", dest="date_to", default="")
    ap.add_argument("--sensitive", choices=["high", "normal"], default="high")
    ap.add_argument("--language", default="en")
    ap.add_argument("--dir", default=str(REPO / "projects"), help="where projects live (default: projects/)")
    a = ap.parse_args()

    if not re.match(r"^[a-z0-9][a-z0-9-]*$", a.name):
        die("--name: use small letters, digits and dashes only, for example riverside-market")
    pdir = Path(a.dir) / a.name
    if (pdir / "project.json").exists():
        die(f"{pdir} already exists. Nothing changed.")
    centre, how = parse_centre(a.centre)
    for sub in ("inbox", "photos", "videos", "out", "transcripts"):
        (pdir / sub).mkdir(parents=True, exist_ok=True)
    project = {
        "name": a.name,
        "title": a.title,
        "centre": centre,
        "centre_from": how,
        "size_m": a.size,
        "dates": {"from": a.date_from, "to": a.date_to},
        "sensitive": a.sensitive,
        "language": a.language,
        "map_file": a.name + "_map",
        "refresh_seconds": 5,
        "voice": "Samantha",
        "rate": 175,
        "credits": [
            "Satellite pictures: Esri World Imagery (Esri, Maxar, Earthstar Geographics).",
            "Field photos and video: the project team.",
            "The voice is a computer voice.",
        ],
    }
    save_json(pdir / "project.json", project)
    save_json(pdir / "data.json", empty_data())
    from datetime import datetime
    now = datetime.now()
    (pdir / "STATUS.md").write_text(STATUS.format(title=a.title, today=date.today().isoformat(),
                                                  time=now.strftime("%H:%M")), encoding="utf-8")
    print(f"Made {pdir}")
    print(f"  centre {centre[0]:.6f}, {centre[1]:.6f} ({how}), radius {a.size:.0f} m, sensitive: {a.sensitive}")
    print("Next: put field material in inbox/, then: python3 tools/intake.py", a.name)


if __name__ == "__main__":
    main()
