#!/usr/bin/env python3
"""Each fact is said in ONE video only. This check fails if a fact is in two videos of the same set.

    python3 tools/check_repeats.py PROJECT                 every video in PROJECT/videos/
    python3 tools/check_repeats.py PROJECT a.json b.json   only these chapter lists (paths, or names in videos/)

Videos belong to a set ("set" in the chapter list; default "main"). Repeats across different sets are allowed.
It also prints the "what is where" list: each fact and the video it is in. Show that list to the owner
before the videos are posted.
Exit code 0 = no repeats, 1 = repeats found.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import die, load_data, project_dir  # noqa: E402


def load_video(pdir, name):
    p = Path(name)
    if not p.exists():
        p = pdir / "videos" / (name if name.endswith(".json") else name + ".json")
    if not p.exists():
        die(f"No chapter list '{name}' (looked in {pdir / 'videos'})")
    v = json.loads(p.read_text(encoding="utf-8"))
    v["_name"] = p.stem
    return v


def facts_of(video):
    out = []
    for ch in video.get("chapters", []):
        out += ch.get("say", [])
    return out


def find_repeats(videos):
    """Returns (problems, where) where where = {set: {fact: [video names]}}."""
    where, problems = {}, []
    for v in videos:
        s = v.get("set", "main")
        seen_here = set()
        for f in facts_of(v):
            if f in seen_here:
                problems.append(f"'{f}' is said twice inside video '{v['_name']}'")
            seen_here.add(f)
            where.setdefault(s, {}).setdefault(f, [])
            if v["_name"] not in where[s][f]:
                where[s][f].append(v["_name"])
    for s, facts in where.items():
        for f, vids in facts.items():
            if len(vids) > 1:
                problems.append(f"'{f}' is in {len(vids)} videos of set '{s}': {', '.join(vids)}")
    return problems, where


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        return
    pdir = project_dir(sys.argv[1])
    names = sys.argv[2:] or [str(p) for p in sorted((pdir / "videos").glob("*.json"))]
    if not names:
        die("No chapter lists in videos/ yet.")
    videos = [load_video(pdir, n) for n in names]
    facts = {f["id"]: f for f in load_data(pdir)["facts"]}
    problems, where = find_repeats(videos)
    print("What is where:")
    for s, fs in where.items():
        print(f"  set '{s}'")
        for f, vids in fs.items():
            text = facts.get(f, {}).get("text", "(fact not found in data.json)")
            print(f"    {', '.join(vids):24} {f:14} {text[:70]}")
    if problems:
        print("\nREPEATS FOUND (each fact belongs in one video only):")
        for p in problems:
            print("  -", p)
        sys.exit(1)
    print("\nOK: no fact is said twice.")


if __name__ == "__main__":
    main()
