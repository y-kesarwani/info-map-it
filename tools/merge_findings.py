#!/usr/bin/env python3
"""Merge a research helper's findings file into the project.

Side agents (or a person) write their findings to a file of their own, so two helpers never edit
data.json at the same time. This tool then adds them to data.json and links them on the board.

    python3 tools/merge_findings.py PROJECT FILE [FILE ...] [--dry-run]

A findings file looks like this (any key can be left out):
    {"searches": 12,
     "facts":  [{"id": "f_x", "topic": "t_x", "text": "...", "source": "...", "how_sure": "likely", "pins": ["p_x"]}],
     "pins":   [{"id": "p_x", "name": "...", "lat": 0, "lng": 0, "kind": "...", "group": "...",
                 "how_sure": "likely", "position_from": "...", "note": "", "sources": [...]}],
     "not_found": [{"topic": "t_x", "note": "searched: ..."}]}

What it does:
- A pin within 30 m of an existing pin with a shared name word is the same place: it is joined
  (sources added) and facts point to the existing pin.
- New pins are added as drafts (draft: true). The owner check (check-place, build-map) takes them out of drafts.
- A fact or pin whose id already exists is NOT overwritten; it is listed so a person can decide.
- Each fact is linked to its topic on the research board. A fact naming a pin that does not exist is
  added without that pin, and listed.
- "not_found" marks the topic as not found, unless it already has facts.
- The searches are added to the running round, if one is running.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import HOW_SURE, distance, load_data, load_json, project_dir, save_json  # noqa: E402

import research_board as rb  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("files", nargs="+")
    ap.add_argument("--dry-run", action="store_true", help="only say what would change")
    a = ap.parse_args()

    pdir = project_dir(a.project)
    data = load_data(pdir)
    board = rb.load_board(pdir)
    topics = {t["id"]: t for t in board["topics"]}
    pin_ids = {p["id"] for p in data["pins"]} | {x["id"] for x in data["lines"]} | {x["id"] for x in data["areas"]}
    fact_ids = {f["id"] for f in data["facts"]}
    added_p = added_f = 0
    skipped, notes = [], []
    searches = 0

    same_as = {}   # helper pin id -> existing pin id (the same place found twice)

    def words(s):
        return {w for w in "".join(c.lower() if c.isalnum() else " " for c in s).split() if len(w) > 2}

    def twin(p):
        # Same place = within 30 m, a shared name word, and not two different kinds
        # (a police station and a hospital in the same town share the town's name).
        for q in data["pins"]:
            kinds = {p.get("kind") or "osm", q.get("kind") or "osm"} - {"osm"}
            if len(kinds) > 1:
                continue
            if distance((p["lat"], p["lng"]), (q["lat"], q["lng"])) <= 30 and words(p["name"]) & words(q["name"]):
                return q
        return None

    for name in a.files:
        f = load_json(name)
        searches += int(f.get("searches", 0) or 0)
        for p in f.get("pins", []):
            q = twin(p) if all(k in p for k in ("name", "lat", "lng")) else None
            if q and p.get("id") != q["id"]:
                same_as[p["id"]] = q["id"]
                q.setdefault("sources", []).extend(s for s in p.get("sources", []) if s not in q.get("sources", []))
                notes.append(f"pin {p['id']} is the same place as {q['id']} (joined, sources added)")
                continue
            if p.get("id") in pin_ids:
                skipped.append(f"pin {p['id']} already exists (kept the old one)")
                continue
            if not all(k in p for k in ("id", "name", "lat", "lng")):
                skipped.append(f"pin without id/name/lat/lng in {name}")
                continue
            p.setdefault("how_sure", "not sure")
            if p["how_sure"] not in HOW_SURE:
                p["how_sure"] = "not sure"
            p["draft"] = True
            p.setdefault("photos", [])
            p.setdefault("sources", [])
            data["pins"].append(p)
            pin_ids.add(p["id"])
            added_p += 1
        for fc in f.get("facts", []):
            if fc.get("id") in fact_ids:
                skipped.append(f"fact {fc['id']} already exists (kept the old one)")
                continue
            if not fc.get("id") or not fc.get("text"):
                skipped.append(f"fact without id or text in {name}")
                continue
            if fc.get("how_sure") not in HOW_SURE:
                fc["how_sure"] = "not sure"
            fc["pins"] = [same_as.get(x, x) for x in fc.get("pins", [])]
            bad = [x for x in fc.get("pins", []) if x not in pin_ids]
            if bad:
                notes.append(f"fact {fc['id']}: unknown place(s) {', '.join(bad)} left out")
                fc["pins"] = [x for x in fc.get("pins", []) if x in pin_ids]
            topic = fc.pop("topic", None)
            data["facts"].append(fc)
            fact_ids.add(fc["id"])
            added_f += 1
            if topic in topics:
                t = topics[topic]
                if fc["id"] not in t.setdefault("facts", []):
                    t["facts"].append(fc["id"])
                for pid in fc.get("pins", []):
                    if pid not in t.setdefault("pins", []):
                        t["pins"].append(pid)
            elif topic:
                notes.append(f"fact {fc['id']}: topic {topic} is not on the board (not linked)")
        for nf in f.get("not_found", []):
            t = topics.get(nf.get("topic"))
            if not t:
                notes.append(f"not found: topic {nf.get('topic')} is not on the board")
                continue
            if t.get("facts"):
                t["note"] = (t.get("note", "") + " | partly: " + nf.get("note", "")).strip(" |")
                continue
            t["status"] = "not found"
            t["note"] = nf.get("note", "")

    running = [r for r in board.get("rounds", []) if not r.get("ended")]
    if running and searches:
        running[-1]["searches"] = int(running[-1].get("searches", 0) or 0) + searches

    print(f"{added_f} fact(s) and {added_p} place(s) to add (places as drafts), {searches} search(es).")
    for s in skipped + notes:
        print("  - " + s)
    if a.dry_run:
        print("Dry run: nothing written.")
        return
    save_json(pdir / "data.json", data)
    rb.refresh(board, pdir)
    save_json(rb.board_path(pdir), board)
    print(f"Saved. Next: python3 tools/research_board.py show {pdir.name}")


if __name__ == "__main__":
    main()
