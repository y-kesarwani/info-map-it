#!/usr/bin/env python3
"""Check that this Mac has every tool the kit needs, and help install what is missing.

    python3 tools/doctor.py            full list: what is there, what is missing, the command to get it
    python3 tools/doctor.py --check    one short summary (the session-start hook runs this)
    python3 tools/doctor.py --install  install what is missing, ASKING before each one
    python3 tools/doctor.py --3d       also check the 3D tools (experimental)

Mac only for now. Everything here is free and runs on the laptop.
"""
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from listen import WHISPER_MODEL  # noqa: E402  (one place for the model path)
from youtube import find_ytdlp  # noqa: E402
WHISPER_URL = "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-large-v3-turbo-q5_0.bin"
CHROME = Path(os.environ.get("CHROME_PATH", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"))


def has(cmd):
    return shutil.which(cmd) is not None


def node_ok():
    if not has("node"):
        return False
    out = subprocess.run(["node", "--version"], capture_output=True, text=True).stdout
    m = re.match(r"v(\d+)", out.strip())
    return bool(m and int(m.group(1)) >= 18)


def pil_ok():
    try:
        import PIL  # noqa: F401
        return True
    except ImportError:
        return False


def pillow_cmd():
    """Homebrew's Python refuses pip installs (PEP 668, 'externally managed'): use brew there."""
    import sysconfig
    managed = (Path(sysconfig.get_paths()["stdlib"]) / "EXTERNALLY-MANAGED").exists()
    if managed and sys.prefix.startswith(("/opt/homebrew", "/usr/local")):
        return "brew install pillow"
    return f"{sys.executable} -m pip install --user Pillow"


# (name, what it is for, check, install command, needed?)
CHECKS = [
    ("python 3.9+", "runs every tool", lambda: sys.version_info >= (3, 9), "xcode-select --install", True),
    ("Pillow", "photos and pictures", pil_ok, pillow_cmd(), True),
    ("Homebrew", "installs the other tools", lambda: has("brew"),
     '/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"', True),
    ("exiftool", "reads place, direction and time from photos and videos", lambda: has("exiftool"), "brew install exiftool", True),
    ("ffmpeg", "sound and video", lambda: has("ffmpeg"), "brew install ffmpeg", True),
    ("say", "the computer voice for videos", lambda: has("say"), "(comes with macOS)", True),
    ("node 18+", "draws the videos", node_ok, "brew install node", True),
    ("renderer packages", "map drawing in the videos", lambda: (REPO / "tools/render/node_modules/maplibre-gl").exists(),
     f"npm install --prefix {REPO / 'tools/render'}", True),
    ("Google Chrome", "the hidden window that draws video frames", lambda: CHROME.exists(),
     "brew install --cask google-chrome", True),
    ("Google Earth Pro", "shows the map", lambda: Path("/Applications/Google Earth Pro.app").exists(),
     "brew install --cask google-earth-pro", True),
    ("whisper-cli", "speech to text for videos and voice notes", lambda: has("whisper-cli"), "brew install whisper-cpp", False),
    ("whisper model", "the speech model (about 550 MB)", lambda: WHISPER_MODEL.exists(),
     f"mkdir -p {WHISPER_MODEL.parent} && curl -L -o {WHISPER_MODEL} {WHISPER_URL}", False),
    ("yt-dlp", "public YouTube research and saved videos (tools/youtube.py; always run it with -4 or it can hang)",
     lambda: find_ytdlp() is not None, "brew install yt-dlp", False),
]
CHECKS_3D = [
    ("python 3.10+ for 3D", "COLMAP needs a newer python", lambda: has("python3.11") or has("python3.12"), "brew install python@3.11", False),
    ("3D venv (pycolmap)", "finds camera positions", lambda: (REPO / "tools/splat/venv/bin/python").exists(),
     f"python3.11 -m venv {REPO / 'tools/splat/venv'} && {REPO / 'tools/splat/venv/bin/pip'} install pycolmap numpy pillow", False),
    ("Brush", "builds the 3D copy (GPU)", lambda: (REPO / "tools/splat/brush").exists(),
     "download the Apple Silicon build from github.com/ArthurBrussee/brush/releases into tools/splat/brush/ (see docs/tools.md)", False),
    ("3D viewer packages", "looks at the 3D copies", lambda: (REPO / "tools/splat/viewer/node_modules").exists(),
     f"npm install --prefix {REPO / 'tools/splat/viewer'}", False),
]


def status_hint():
    """Short line per project: where it stands (the 'Now' part of its STATUS.md)."""
    lines = []
    for st in sorted((REPO / "projects").glob("*/STATUS.md")):
        text = st.read_text(encoding="utf-8")
        m = re.search(r"## Now\s*\n(.*?)(\n## |\Z)", text, re.S)
        now = " ".join(x.strip("- ").strip() for x in (m.group(1) if m else "").strip().splitlines()[:2])
        lines.append(f"  {st.parent.name}: {now[:110]}  (read {st.relative_to(REPO)} first)")
    return lines


def main():
    a = sys.argv[1:]
    checks = CHECKS + (CHECKS_3D if "--3d" in a else [])
    if platform.system() != "Darwin":
        print("info-map-it: this kit is Mac only for now (Google Earth Pro, the 'say' voice, Mac tools).")
    results = [(n, why, ok(), cmd, need) for n, why, ok, cmd, need in checks]
    missing = [r for r in results if not r[2]]

    if "--check" in a:
        need = [r[0] for r in missing if r[4]]
        nice = [r[0] for r in missing if not r[4]]
        if not missing:
            print("info-map-it: all tools ready.")
        else:
            print("info-map-it: missing " + ", ".join(need + [n + " (optional)" for n in nice]) + ". Run the setup skill.")
        hints = status_hint()
        if hints:
            print("Projects (read the STATUS before working):")
            print("\n".join(hints))
        return

    for n, why, ok, cmd, need in results:
        mark = "ok     " if ok else ("MISSING" if need else "missing (optional)")
        print(f"{mark:19} {n:22} {why}")
        if not ok:
            print(f"{'':19} get it: {cmd}")
    if not missing:
        print("\nAll tools ready.")
        return
    if "--install" not in a:
        print("\nTo install, run: python3 tools/doctor.py --install  (it asks before each one)")
        return
    for n, why, ok, cmd, need in missing:
        if cmd.startswith("(") or cmd.startswith("download"):
            print(f"\n{n}: do this by hand: {cmd}")
            continue
        try:
            yes = input(f"\nInstall {n} ({why})?\n  {cmd}\n[y/N] ").strip().lower() == "y"
        except EOFError:
            yes = False
        if yes:
            subprocess.run(cmd, shell=True)
    print("\nDone. Run python3 tools/doctor.py again to see what is left.")


if __name__ == "__main__":
    main()
