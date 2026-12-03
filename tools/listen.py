#!/usr/bin/env python3
"""Speech to text for any sound or video file. One tool for the whole kit.

    python3 tools/listen.py FILE [--lang auto|en|hi|...] [--out TXT]

Steps: ffmpeg turns the sound into 16 kHz mono WAV, then whisper-cli (Homebrew whisper-cpp)
turns it into text. Each line of the text file starts with its time in seconds:

    [12.4 - 15.9] the gate opens at six

--lang   the spoken language. "auto" lets whisper guess. Default: auto.
         Hindi: force "hi". Speech that mixes Hindi with a regional language: also use "hi".
         Forcing some regional languages the model knows poorly (for example "gu") gives rubbish.
--out    the text file to write. Default: FILE with .txt next to it.

Needs: ffmpeg, whisper-cli and the model (python3 tools/doctor.py shows how to get them).
The model path can be changed with the WHISPER_MODEL environment variable.
It uses the GPU and can take a minute or more for a few minutes of sound. Nothing is uploaded.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

WHISPER_MODEL = Path(os.environ.get("WHISPER_MODEL") or
                     Path.home() / ".cache" / "whisper-cpp" / "ggml-large-v3-turbo-q5_0.bin")
BAD_LANGS = {"gu": "This model gives rubbish when forced to this language. For speech mixed with Hindi, use --lang hi."}


def ready():
    """None if speech to text can run, else a short reason."""
    if not shutil.which("ffmpeg"):
        return "ffmpeg is missing (brew install ffmpeg)"
    if not shutil.which("whisper-cli"):
        return "whisper-cli is missing (brew install whisper-cpp)"
    if not WHISPER_MODEL.exists():
        return f"the whisper model is missing at {WHISPER_MODEL} (python3 tools/doctor.py shows how to get it)"
    return None


def fmt(sec):
    return f"{sec:.1f}"


def transcribe(src, out_txt=None, lang="auto", quiet=False):
    """Turn speech in src into text with timestamps. Returns the text file (Path), or None."""
    src = Path(src)
    out_txt = Path(out_txt) if out_txt else src.with_suffix(".txt")
    why = ready()
    if why:
        print(f"  (speech to text skipped: {why})")
        return None
    lang = (lang or "auto").lower()
    if lang in BAD_LANGS and not quiet:
        print("  warning: " + BAD_LANGS[lang])
    out_txt.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="listen_") as tmp:
        wav = Path(tmp) / "sound.16k.wav"
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vn", "-ar", "16000", "-ac", "1", str(wav)],
                           capture_output=True, text=True)
        if r.returncode != 0 or not wav.exists():
            print(f"  (ffmpeg could not read the sound in {src.name}: {r.stderr.strip()[:200]})")
            return None
        base = Path(tmp) / "out"
        cmd = ["whisper-cli", "-m", str(WHISPER_MODEL), "-f", str(wav), "-oj", "-of", str(base), "-np", "-l", lang]
        r = subprocess.run(cmd, capture_output=True, text=True)
        js = base.with_suffix(".json")
        if r.returncode != 0 or not js.exists():
            print(f"  (whisper failed on {src.name}: {r.stderr.strip()[-300:]})")
            return None
        data = json.loads(js.read_text(encoding="utf-8", errors="replace"))
    lines = []
    for seg in data.get("transcription", []):
        text = (seg.get("text") or "").strip()
        if not text:
            continue
        off = seg.get("offsets", {})
        lines.append(f"[{fmt(off.get('from', 0) / 1000)} - {fmt(off.get('to', 0) / 1000)}] {text}")
    found = data.get("result", {}).get("language", lang)
    head = f"# {src.name}  (speech to text by whisper, language: {found})"
    out_txt.write_text(head + "\n" + "\n".join(lines) + "\n", encoding="utf-8")
    return out_txt


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--lang", default="auto", help="auto, en, hi, ... (see above about regional languages)")
    ap.add_argument("--out", default=None, help="text file to write (default: FILE.txt)")
    a = ap.parse_args()
    src = Path(a.file)
    if not src.exists():
        print(f"No file: {src}", file=sys.stderr)
        sys.exit(1)
    txt = transcribe(src, a.out, a.lang)
    if not txt:
        sys.exit(2)
    n = len(txt.read_text(encoding="utf-8").splitlines()) - 1
    print(f"Wrote {txt} ({n} lines)")


if __name__ == "__main__":
    main()
