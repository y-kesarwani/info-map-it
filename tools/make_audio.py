#!/usr/bin/env python3
"""Speak every line of a video's story with the Mac voice and work out the timing.

    python3 tools/make_audio.py PROJECT VIDEO

Reads  PROJECT/build/VIDEO/story.json   (made by tools/make_story.py)
Writes PROJECT/build/VIDEO/narration.wav (the whole voice track) and timeline.json (when each step starts and ends).
The voice is the Mac's built-in `say` command, so nothing leaves the laptop. Spoken lines are cached in
build/VIDEO/clips/, so a second run only speaks the lines that changed.
Everything is written inside the project's own build folder (projects/NAME/build/VIDEO/). Nothing goes to a shared folder.

Own voice (optional): in project.json set  "voice": "clone"  and  "voice_cmd": "path/to/your_tool --flag".
For every line the tool is called as (no shell, the text is one argument):
    <voice_cmd words...> "<text>" OUT.wav
It must write a WAV file to OUT.wav and exit with 0. The output is converted to 48 kHz mono. Lines are cached by text,
so only changed lines are made again. Without this setting the Mac `say` voice is used.
"""
import array
import hashlib
import json
import shlex
import subprocess
import sys
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import die, load_json, project_dir  # noqa: E402

RATE = 48000
LEAD = 0.35      # seconds of picture before the voice starts in each step
PAD = 0.7        # seconds of quiet after the voice in each step


def speak(clips, text, voice, speed, voice_cmd=None):
    key = hashlib.sha1(f"{voice}|{speed}|{voice_cmd or ''}|{text}".encode()).hexdigest()[:16]
    wav = clips / f"{key}.wav"
    if not wav.exists() and voice_cmd:
        raw = clips / f"{key}_raw.wav"
        r = subprocess.run(shlex.split(voice_cmd) + [text, str(raw)])
        if r.returncode != 0 or not raw.exists():
            die(f"voice_cmd failed (exit {r.returncode}) for line: {text[:60]}")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-ar", str(RATE), "-ac", "1",
                        "-c:a", "pcm_s16le", str(wav)], check=True)
        raw.unlink()
    elif not wav.exists():
        aiff = clips / f"{key}.aiff"
        subprocess.run(["say", "-v", voice, "-r", str(speed), "-o", str(aiff), text], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(aiff), "-ar", str(RATE), "-ac", "1",
                        "-c:a", "pcm_s16le", str(wav)], check=True)
        aiff.unlink()
    with wave.open(str(wav)) as w:
        return wav, w.getnframes() / w.getframerate()


def main():
    if len(sys.argv) != 3:
        die(__doc__)
    pdir = project_dir(sys.argv[1])
    build = pdir / "build" / sys.argv[2]
    story = load_json(build / "story.json")
    project = load_json(pdir / "project.json")
    voice_cmd = None
    if story.get("voice") == "clone":
        voice_cmd = project.get("voice_cmd")
        if not voice_cmd:
            die('project.json has "voice": "clone" but no "voice_cmd". See the top of tools/make_audio.py.')
    clips = build / "clips"
    clips.mkdir(parents=True, exist_ok=True)
    t = 0.0
    beats, placed = [], []
    for i, beat in enumerate(story["beats"]):
        b = dict(beat)
        b["i"], b["t0"] = i, round(t, 3)
        if beat.get("say"):
            wav, secs = speak(clips, beat["say"], story["voice"], story["rate"], voice_cmd)
            b["voice_at"], b["voice_secs"] = round(t + LEAD, 3), round(secs, 3)
            dur = LEAD + secs + beat.get("pad", PAD)
            placed.append((wav, t + LEAD))
        else:
            dur = beat.get("dur", 3)
        need = beat.get("move", 0) + 0.3        # a step lasts at least as long as its camera move and its last item
        for item in beat.get("pins", []) + beat.get("lines", []):
            if isinstance(item, dict):
                need = max(need, item.get("at", 0) + item.get("draw", 0) + 0.8)
        t += max(dur, need)
        b["t1"] = round(t, 3)
        beats.append(b)
    total = t

    samples = array.array("h", bytes(int(total * RATE) * 2 + 2))
    for wav, at in placed:
        with wave.open(str(wav)) as w:
            clip = array.array("h", w.readframes(w.getnframes()))
        start = int(at * RATE)
        samples[start:start + len(clip)] = clip
    with wave.open(str(build / "narration.wav"), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes(samples.tobytes())

    timeline = {k: story[k] for k in ("title", "fps", "width", "height", "cams", "pins", "lines", "routes")}
    if story.get("credits_html"):
        timeline["credits_html"] = story["credits_html"]
    for k in ("buildings3d", "clips", "internal_only"):       # passed on to the renderer
        if story.get(k):
            timeline[k] = story[k]
    timeline["total"] = round(total, 3)
    timeline["beats"] = beats
    (build / "timeline.json").write_text(json.dumps(timeline, indent=1, ensure_ascii=False), encoding="utf-8")
    words = sum(len(b.get("say", "").split()) for b in beats)
    print(f"{len(beats)} steps, {words} spoken words, video length {int(total // 60)} min {total % 60:.0f} s")
    for b in beats:
        print(f"  {b['t0']:6.1f}s  {b.get('scene', '')[:26]:26}  {b.get('say', '(no voice)')[:70]}")
    if total > 180:
        print("WARNING: longer than 3 minutes. Split it into two videos.")


if __name__ == "__main__":
    main()
