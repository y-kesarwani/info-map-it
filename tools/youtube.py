#!/usr/bin/env python3
"""Public YouTube research, without logging in. Uses yt-dlp (always with -4, or it can hang).

    python3 tools/youtube.py search   PROJECT "query" [--n 10] [--shorts] [--cc-only] [--quick]
    python3 tools/youtube.py details  PROJECT VIDEO_ID
    python3 tools/youtube.py captions PROJECT VIDEO_ID [--lang en,hi]
    python3 tools/youtube.py listen   PROJECT VIDEO_ID [--lang auto|en|hi]
    python3 tools/youtube.py fetch    PROJECT VIDEO_ID --why "..." [--from S --to S] [--max-height 1080]
    python3 tools/youtube.py list     PROJECT

search    finds videos and saves them to projects/NAME/research/youtube.json (new ones are added,
          old ones kept). For each result it also reads the video page for the upload day, the licence
          (Creative Commons or standard) and which captions exist; --quick skips that (faster, less known).
          --shorts also searches with "#shorts". --cc-only keeps Creative Commons videos only.
captions  saves the captions (made by the uploader first, else YouTube's automatic ones) as plain text
          with times in seconds: research/transcripts/VIDEO_ID.txt. Nothing else is downloaded.
listen    for a video with no captions: saves the sound only (smallest) and turns it into text
          with tools/listen.py (whisper, on this laptop).
fetch     saves the video (at most 1080p) into research/downloads/ for pictures or 3D, and writes
          where it came from in research/DOWNLOADS.md. --why is required. --from/--to (seconds) save a part.
list      shows what youtube.json holds.

VIDEO_ID can also be a full YouTube link.

Licence: only Creative Commons videos may give pictures for the videos (with credit). Standard
licence videos are for checking facts inside the team only.

Pacing: it waits 2 to 4 seconds between calls. If YouTube asks to sign in, says "not a bot" or
"429 Too Many Requests", it waits and tries again slowly up to 3 times, then stops that video and
prints BLOCKED. Then ask the user: skip it, or use their browser login after telling them the risk
(an account can be limited or suspended). Only then pass --cookies-from-browser BROWSER
(chrome, safari, firefox). Cookies are NEVER used by default.

yt-dlp is found on the PATH, or in the YTDLP environment variable. Install: brew install yt-dlp
"""
import argparse
import json
import os
import random
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import quote_plus

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import REPO, die, load_json, project_dir, save_json  # noqa: E402

BLOCK_SIGNS = ("sign in to confirm", "not a bot", "http error 429", "too many requests")
RETRY_WAITS = (20, 45, 90)
CC_FILTER = "EgIwAQ%3D%3D"   # YouTube's own "Creative Commons" search filter
BLOCKED_EXIT = 3
_last_call = [0.0]


class Blocked(Exception):
    pass


def find_ytdlp():
    """Path to yt-dlp, or None."""
    env = os.environ.get("YTDLP")
    if env and Path(env).exists():
        return env
    for p in (shutil.which("yt-dlp"), REPO / "tools" / "splat" / "venv" / "bin" / "yt-dlp"):
        if p and Path(p).exists():
            return str(p)
    return None


def video_id(text):
    m = re.search(r"(?:v=|youtu\.be/|shorts/|embed/|live/)([A-Za-z0-9_-]{11})", text)
    if m:
        return m.group(1)
    if re.match(r"^[A-Za-z0-9_-]{11}$", text):
        return text
    die(f"Cannot read a video id from '{text}'")


def url_of(vid):
    return f"https://www.youtube.com/watch?v={vid}"


def pace():
    gap = time.time() - _last_call[0]
    want = random.uniform(2, 4)
    if _last_call[0] and gap < want:
        time.sleep(want - gap)


def run_ytdlp(args, a, what, timeout=600):
    """Run yt-dlp with -4 and pacing. Retries slowly when YouTube blocks. Raises Blocked."""
    exe = find_ytdlp()
    if not exe:
        die("yt-dlp is missing. Install it: brew install yt-dlp   (or set YTDLP to its path)")
    cmd = [exe, "-4", "--socket-timeout", "30", "--no-warnings"]
    if getattr(a, "cookies_from_browser", None):
        cmd += ["--cookies-from-browser", a.cookies_from_browser]
    cmd += args
    for attempt in range(len(RETRY_WAITS) + 1):
        pace()
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
            err = r.stderr or ""
        except subprocess.TimeoutExpired:
            r, err = None, "timed out"
        _last_call[0] = time.time()
        if r is not None and r.returncode == 0:
            return r.stdout
        low = err.lower()
        if any(s in low for s in BLOCK_SIGNS) or err == "timed out":
            if attempt < len(RETRY_WAITS):
                wait = RETRY_WAITS[attempt]
                print(f"  YouTube is slowing us down on {what} ({first_error(err)}). Waiting {wait} s, then trying again.")
                time.sleep(wait)
                continue
            raise Blocked(what)
        raise RuntimeError(first_error(err) or f"yt-dlp failed on {what}")
    raise Blocked(what)


def first_error(err):
    for line in (err or "").splitlines():
        if "ERROR" in line or line.strip():
            return line.replace("ERROR:", "").strip()[:200]
    return ""


def blocked(vid):
    print(f"BLOCKED: {vid} — ask the user: skip, or use their browser login (cookies) after telling them the risk")
    sys.exit(BLOCKED_EXIT)


# ---- the research/youtube.json file ----

def research_dir(pdir):
    d = pdir / "research"
    d.mkdir(exist_ok=True)
    return d


def load_store(pdir):
    store = load_json(research_dir(pdir) / "youtube.json", {"searches": [], "videos": []})
    store.setdefault("searches", [])
    store.setdefault("videos", [])
    return store


def save_store(pdir, store):
    save_json(research_dir(pdir) / "youtube.json", store)


def upsert(store, row):
    """Add a video, or fill in an old one. Known values are never wiped by empty ones."""
    for v in store["videos"]:
        if v["id"] == row["id"]:
            for k, val in row.items():
                if k == "found_by":
                    v.setdefault("found_by", [])
                    v["found_by"] += [q for q in val if q not in v["found_by"]]
                elif val not in (None, "", [], {}) and not (val == "unknown" and v.get(k)):
                    v[k] = val
            return v
    store["videos"].append(row)
    return row


def get_video(store, vid):
    for v in store["videos"]:
        if v["id"] == vid:
            return v
    return None


def licence_of(meta):
    text = meta.get("license") or ""
    if "creative commons" in text.lower():
        return "creative commons", text
    return "standard", text or "standard YouTube licence"


def day(ud):
    return f"{ud[:4]}-{ud[4:6]}-{ud[6:]}" if ud and len(ud) == 8 else (ud or "")


def mmss(sec):
    if not isinstance(sec, (int, float)):
        return "?"
    sec = int(sec)
    return f"{sec // 3600}:{sec % 3600 // 60:02d}:{sec % 60:02d}" if sec >= 3600 else f"{sec // 60}:{sec % 60:02d}"


def row_from_meta(meta, query=None):
    lic, lic_text = licence_of(meta)
    row = {
        "id": meta["id"], "url": url_of(meta["id"]), "title": meta.get("title", ""),
        "channel": meta.get("channel") or meta.get("uploader") or "",
        "channel_url": meta.get("channel_url") or meta.get("uploader_url") or "",
        "upload_date": day(meta.get("upload_date")), "duration": meta.get("duration"),
        "is_short": "/shorts/" in (meta.get("webpage_url") or "") or (meta.get("duration") or 999) <= 60,
        "licence": lic, "licence_text": lic_text, "language": meta.get("language") or "",
        "captions": {"by_uploader": sorted((meta.get("subtitles") or {}).keys()),
                     "automatic": sorted(k for k in (meta.get("automatic_captions") or {}).keys() if k.endswith("-orig"))},
        "views": meta.get("view_count"), "checked": datetime.now().strftime("%Y-%m-%d"),
    }
    if query:
        row["found_by"] = [query]
    return row


def fetch_meta(vid, a):
    out = run_ytdlp(["-J", "--skip-download", "--no-playlist", url_of(vid)], a, vid, timeout=180)
    return json.loads(out)


def print_row(v):
    lic = {"creative commons": "CC", "standard": "std"}.get(v.get("licence"), "?")
    caps = v.get("captions") or {}
    cap = ",".join(caps.get("by_uploader", [])) or ("auto:" + ",".join(c.replace("-orig", "") for c in caps.get("automatic", []))
                                                   if caps.get("automatic") else "-")
    short = " SHORT" if v.get("is_short") else ""
    print(f"  {v['id']}  {v.get('upload_date') or '????-??-??':10}  {mmss(v.get('duration')):>7}  {lic:3}  "
          f"captions {cap:10}  {v.get('channel', '')[:24]:24}  {v.get('title', '')[:70]}{short}")


# ---- commands ----

def cmd_search(a, pdir):
    store = load_store(pdir)
    queries = [(a.query, False)] + ([(a.query + " #shorts", True)] if a.shorts else [])
    found = []
    for q, from_shorts in queries:
        if a.cc_only:
            target = f"https://www.youtube.com/results?search_query={quote_plus(q)}&sp={CC_FILTER}"
            args = ["--flat-playlist", "-J", "--playlist-end", str(a.n), target]
        else:
            args = ["--flat-playlist", "-J", f"ytsearch{a.n}:{q}"]
        try:
            res = json.loads(run_ytdlp(args, a, f'search "{q}"', timeout=180))
        except Blocked:
            blocked(f'search "{q}"')
        for e in res.get("entries") or []:
            if not e or not e.get("id") or e.get("_type") not in (None, "url") or len(e["id"]) != 11:
                continue
            row = {"id": e["id"], "url": url_of(e["id"]), "title": e.get("title", ""),
                   "channel": e.get("channel") or e.get("uploader") or "", "channel_url": e.get("channel_url") or "",
                   "duration": e.get("duration"), "views": e.get("view_count"),
                   "is_short": "/shorts/" in (e.get("url") or "") or (from_shorts and (e.get("duration") or 999) <= 180),
                   "found_by": [q]}
            if row["id"] not in [f["id"] for f in found]:
                found.append(row)
    print(f"{len(found)} video(s) found. " + ("Reading each video page (upload day, licence, captions)..."
                                              if not a.quick and found else ""))
    for row in found:
        if not a.quick:
            try:
                full = row_from_meta(fetch_meta(row["id"], a), row["found_by"][0])
                full["is_short"] = full["is_short"] or row["is_short"]
                row.update(full)
            except Blocked:
                print(f"BLOCKED: {row['id']} — ask the user: skip, or use their browser login (cookies) after telling them the risk")
                row["licence"] = "unknown"
            except RuntimeError as err:
                print(f"  {row['id']}: could not read the page ({err})")
                row["licence"] = "unknown"
    if a.cc_only:
        dropped = [r for r in found if r.get("licence") == "standard"]
        found = [r for r in found if r.get("licence") != "standard"]
        if dropped:
            print(f"  {len(dropped)} result(s) were standard licence and were left out (--cc-only).")
    for row in found:
        upsert(store, row)
    store["searches"].append({"query": a.query, "when": datetime.now().strftime("%Y-%m-%d %H:%M"), "n": a.n,
                              "shorts": a.shorts, "cc_only": a.cc_only, "ids": [r["id"] for r in found]})
    save_store(pdir, store)
    for row in found:
        print_row(get_video(store, row["id"]))
    print(f"Saved to {research_dir(pdir) / 'youtube.json'}  (CC = Creative Commons, std = standard licence)")


def cmd_details(a, pdir):
    vid = video_id(a.video)
    store = load_store(pdir)
    try:
        row = upsert(store, row_from_meta(fetch_meta(vid, a)))
    except Blocked:
        blocked(vid)
    except RuntimeError as err:
        die(f"{vid}: {err}")
    save_store(pdir, store)
    print_row(row)


def vtt_to_lines(text):
    """WebVTT -> ["[12.4 - 15.0] words", ...]. Drops the repeated lines that automatic captions roll over."""
    out, recent = [], []
    blocks = re.split(r"\n\s*\n", text.replace("\r", ""))
    stamp = re.compile(r"(\d+):(\d\d):(\d\d)[.,](\d{3})\s+-->\s+(\d+):(\d\d):(\d\d)[.,](\d{3})")
    for b in blocks:
        lines = b.strip().split("\n")
        idx = next((i for i, l in enumerate(lines) if "-->" in l), None)
        if idx is None:
            continue
        m = stamp.search(lines[idx])
        if not m:
            continue
        g = [int(x) for x in m.groups()]
        start = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
        end = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
        for line in lines[idx + 1:]:
            clean = re.sub(r"<[^>]+>", "", line)
            clean = clean.replace("&nbsp;", " ").replace("&amp;", "&").replace("&gt;", ">").replace("&lt;", "<").strip()
            if not clean or clean in recent:
                continue
            out.append(f"[{start:.1f} - {end:.1f}] {clean}")
            recent = (recent + [clean])[-4:]
    return out


def pick_track(meta, langs):
    """Best caption track: by the uploader first, then automatic in the spoken language, then automatic translated."""
    subs, auto = meta.get("subtitles") or {}, meta.get("automatic_captions") or {}
    for l in langs:
        for k in subs:
            if k == l or k.startswith(l + "-"):
                return k, False, "by the uploader"
    for l in langs:
        if l + "-orig" in auto:
            return l + "-orig", True, "automatic (YouTube speech to text)"
    for l in langs:
        if l in auto:
            return l, True, "automatic, machine-translated by YouTube (weak)"
    return None, None, None


def cmd_captions(a, pdir):
    vid = video_id(a.video)
    langs = [x.strip() for x in a.lang.split(",") if x.strip()]
    store = load_store(pdir)
    try:
        meta = fetch_meta(vid, a)
    except Blocked:
        blocked(vid)
    except RuntimeError as err:
        die(f"{vid}: {err}")
    row = upsert(store, row_from_meta(meta))
    track, is_auto, kind = pick_track(meta, langs)
    if not track:
        save_store(pdir, store)
        print(f"No captions in {','.join(langs)} for {vid}. Turn the sound into text instead:\n"
              f"  python3 tools/youtube.py listen {pdir.name} {vid}")
        sys.exit(2)
    tdir = research_dir(pdir) / "transcripts"
    vdir = tdir / "vtt"
    vdir.mkdir(parents=True, exist_ok=True)
    args = ["--skip-download", "--no-playlist", "--sub-format", "vtt", "--sub-langs", track,
            "--write-auto-subs" if is_auto else "--write-subs", "-o", str(vdir / "%(id)s.%(ext)s"), url_of(vid)]
    try:
        run_ytdlp(args, a, vid, timeout=180)
    except Blocked:
        blocked(vid)
    except RuntimeError as err:
        die(f"{vid}: {err}")
    vtts = sorted(vdir.glob(f"{vid}*.vtt"), key=lambda p: p.stat().st_mtime)
    if not vtts:
        die(f"{vid}: yt-dlp said yes but no caption file came. Try: python3 tools/youtube.py listen {pdir.name} {vid}")
    lines = vtt_to_lines(vtts[-1].read_text(encoding="utf-8", errors="replace"))
    out = tdir / f"{vid}.txt"
    head = (f"# {vid}  {meta.get('title', '')}\n# {url_of(vid)}  channel: {row.get('channel', '')}  "
            f"uploaded: {row.get('upload_date', '')}\n# captions: {track}, {kind}. Times are seconds into the video.")
    out.write_text(head + "\n" + "\n".join(lines) + "\n", encoding="utf-8")
    row["transcript"] = str(out.relative_to(pdir))
    row["transcript_from"] = f"captions {track} ({kind})"
    save_store(pdir, store)
    print(f"Wrote {out} ({len(lines)} lines, captions {track}: {kind})")


def cmd_listen(a, pdir):
    import listen
    vid = video_id(a.video)
    project = load_json(pdir / "project.json")
    lang = a.lang or project.get("language") or "auto"
    adir = research_dir(pdir) / "audio"
    adir.mkdir(exist_ok=True)
    args = ["--no-playlist", "-f", "worstaudio[ext=m4a]/worstaudio/worst", "-x", "--audio-format", "m4a",
            "-o", str(adir / "%(id)s.%(ext)s"), url_of(vid)]
    try:
        run_ytdlp(args, a, vid, timeout=900)
    except Blocked:
        blocked(vid)
    except RuntimeError as err:
        die(f"{vid}: {err}")
    audio = adir / f"{vid}.m4a"
    if not audio.exists():
        die(f"{vid}: the sound file did not arrive in {adir}")
    out = research_dir(pdir) / "transcripts" / f"{vid}.txt"
    print(f"Sound saved ({audio.stat().st_size // 1024} KB). Turning it into text (language: {lang}); this can take a few minutes...")
    txt = listen.transcribe(audio, out, lang)
    if not txt:
        sys.exit(2)
    store = load_store(pdir)
    row = upsert(store, {"id": vid, "url": url_of(vid), "transcript": str(txt.relative_to(pdir)),
                         "transcript_from": f"sound, whisper on this laptop (language {lang})"})
    save_store(pdir, store)
    print(f"Wrote {txt}. Times are seconds into the video. Speech to text makes mistakes: check names and numbers.")
    return row


def cmd_fetch(a, pdir):
    vid = video_id(a.video)
    store = load_store(pdir)
    try:
        meta = fetch_meta(vid, a)
    except Blocked:
        blocked(vid)
    except RuntimeError as err:
        die(f"{vid}: {err}")
    row = upsert(store, row_from_meta(meta))
    ddir = research_dir(pdir) / "downloads"
    ddir.mkdir(exist_ok=True)
    h = a.max_height
    part = ""
    name = vid
    args = ["--no-playlist", "-f", f"bv*[height<={h}][ext=mp4]+ba[ext=m4a]/b[height<={h}]/bv*[height<={h}]+ba",
            "--merge-output-format", "mp4"]
    if a.start is not None or a.end is not None:
        s = f"{a.start or 0:g}"
        e = f"{a.end:g}" if a.end is not None else "inf"
        part = f"{s}-{e} s"
        name = f"{vid}_{s}-{e}"
        args += ["--download-sections", f"*{s}-{e}", "--force-keyframes-at-cuts"]
    args += ["-o", str(ddir / f"{name}.%(ext)s"), url_of(vid)]
    print(f"Saving {vid} (at most {h}p{', part ' + part if part else ''})...")
    try:
        run_ytdlp(args, a, vid, timeout=3600)
    except Blocked:
        blocked(vid)
    except RuntimeError as err:
        die(f"{vid}: {err}")
    got = sorted(ddir.glob(f"{name}.*"), key=lambda p: p.stat().st_mtime)
    got = [g for g in got if g.suffix in (".mp4", ".webm", ".mkv")]
    if not got:
        die(f"{vid}: the video file did not arrive in {ddir}")
    f = got[-1]
    log = research_dir(pdir) / "DOWNLOADS.md"
    if not log.exists():
        log.write_text("# Saved public videos\n\nWhere each saved video came from. Standard licence: for checking inside "
                       "the team only. Creative Commons: pictures may be used with credit.\n\n"
                       "| saved | file | link | title | channel | uploaded | licence | part | why |\n"
                       "|---|---|---|---|---|---|---|---|---|\n", encoding="utf-8")
    cell = lambda x: str(x or "").replace("|", "/").replace("\n", " ")
    with log.open("a", encoding="utf-8") as fh:
        fh.write("| " + " | ".join(cell(x) for x in (
            datetime.now().strftime("%Y-%m-%d %H:%M"), f.name, url_of(vid), meta.get("title"), row.get("channel"),
            row.get("upload_date"), row.get("licence_text"), part or "whole", a.why)) + " |\n")
    row.setdefault("downloads", [])
    if f.name not in row["downloads"]:
        row["downloads"].append(f.name)
    save_store(pdir, store)
    print(f"Saved {f} ({f.stat().st_size / (1024 * 1024):.1f} MB). Logged in {log}.")
    if row.get("licence") != "creative commons":
        print("Standard licence: use it for checking inside the team only. Its pictures cannot go in the videos.")
    else:
        print(f"Creative Commons: pictures may be used with credit to '{row.get('channel')}'.")


def cmd_list(a, pdir):
    store = load_store(pdir)
    print(f"{len(store['videos'])} video(s), {len(store['searches'])} search(es) in {research_dir(pdir) / 'youtube.json'}")
    for v in store["videos"]:
        print_row(v)
        extra = [x for x in (v.get("transcript"), ", ".join(v.get("downloads", []))) if x]
        if extra:
            print("      " + "  ".join(extra))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common_args(p, video=True):
        p.add_argument("project")
        if video:
            p.add_argument("video", help="video id or link")
        p.add_argument("--cookies-from-browser", metavar="BROWSER", default=None,
                       help="ONLY after the user agreed and was told the risk. Never by default.")
        return p

    p = common_args(sub.add_parser("search", help="find videos"), video=False)
    p.add_argument("query")
    p.add_argument("--n", type=int, default=10)
    p.add_argument("--shorts", action="store_true", help='also search with "#shorts"')
    p.add_argument("--cc-only", action="store_true", help="Creative Commons videos only")
    p.add_argument("--quick", action="store_true", help="do not read each video page (no upload day or licence)")
    common_args(sub.add_parser("details", help="upload day, licence and captions of one video"))
    p = common_args(sub.add_parser("captions", help="captions as plain text with times"))
    p.add_argument("--lang", default="en,hi", help="wanted languages, best first (default en,hi)")
    p = common_args(sub.add_parser("listen", help="sound only, then speech to text"))
    p.add_argument("--lang", default=None, help="auto, en, hi, ... (default: the project language)")
    p = common_args(sub.add_parser("fetch", help="save the video for pictures or 3D"))
    p.add_argument("--why", required=True, help="why it is saved (goes into DOWNLOADS.md)")
    p.add_argument("--from", dest="start", type=float, default=None, help="start, seconds")
    p.add_argument("--to", dest="end", type=float, default=None, help="end, seconds")
    p.add_argument("--max-height", type=int, default=1080, choices=[360, 480, 720, 1080])
    common_args(sub.add_parser("list", help="what is saved so far"), video=False)

    a = ap.parse_args()
    pdir = project_dir(a.project)
    if a.cookies_from_browser:
        print(f"NOTE: using the {a.cookies_from_browser} browser login. Only do this if the user agreed after "
              "hearing the risk. Going slowly.")
    if a.cmd != "list" and not find_ytdlp():
        die("yt-dlp is missing. Install it: brew install yt-dlp   (or set YTDLP to its path)")
    {"search": cmd_search, "details": cmd_details, "captions": cmd_captions, "listen": cmd_listen,
     "fetch": cmd_fetch, "list": cmd_list}[a.cmd](a, pdir)


if __name__ == "__main__":
    main()
