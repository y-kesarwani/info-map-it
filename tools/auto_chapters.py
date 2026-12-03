#!/usr/bin/env python3
"""Make ONE short story video (chapter list) and a one-page summary from the research board.

    python3 tools/auto_chapters.py PROJECT [--video story] [--max-min 3]

Reads   PROJECT/project.json, data.json, research_board.json
Writes  PROJECT/videos/<video>.json   chapter list (same format as hand-made ones, plus the v2 keys below)
        PROJECT/summary.md            one page: what we found, how sure, sources, what is not found yet
Then:   python3 tools/make_story.py PROJECT <video>   and   tools/make_audio.py   and   tools/render/render.mjs

Chapters, in this order: 1 Where it is, 2 Getting in, 3 Inside, then one chapter per lens of the board
(topics of that lens), then "Still not known" (topics whose status is "open" or "not found").

Rules it follows
  - Only facts with how_sure "sure" or "likely" are said. Likely facts are marked by make_story ("Likely: ").
  - Draft pins and "not sure" facts are never said as fact. Draft pins of open topics are only SHOWN in the last
    chapter, labelled "not checked yet".
  - Each fact is in one chapter only.
  - A fact that names a place with no photo is still said; the place is shown on the map only and the video
    says "No photo yet" (chapter key "allow_no_photo").
  - View of a chapter: "street" when a place has projects/NAME/3d/<pin_id>/fly.mp4, "flat" when everything shown is
    "not sure" (or nothing is shown), else "3d". The video gets "buildings3d": true.
  - Length stays under --max-min (about 2.6 words a second). When too long, the least important facts are dropped
    first (by topic priority: low, normal, high, then core; every chapter keeps one fact).
    The list of what was dropped is printed.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import die, load_data, load_json, project_dir, save_json  # noqa: E402

WPS = 2.6                  # spoken words per second (Mac voice)
STEP_SECS = 1.4            # pause per step, as in make_story
CHAPTER_SECS = 4.0         # camera move per chapter, as in make_story
FIXED_SECS = 10.0          # credits card and a little margin
CORE = [("t_where", "Where it is"), ("t_getting_in", "Getting in"), ("t_inside", "Inside")]
SAYABLE = ("sure", "likely")
LINE_KINDS = ("road", "route", "walk", "diversion", "closed")
MAX_QUESTIONS = 6


def words_of(text, how_sure):
    return len((("Likely: " if how_sure == "likely" else "") + text).split())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("--video", default="story")
    ap.add_argument("--max-min", type=float, default=3.0)
    a = ap.parse_args()
    pdir = project_dir(a.project)
    project = load_json(pdir / "project.json")
    data = load_data(pdir)
    board = load_json(pdir / "research_board.json")
    pins = {p["id"]: p for p in data["pins"]}
    facts = {f["id"]: f for f in data["facts"]}
    areas = {x["id"]: x for x in data["areas"]}
    lines = {x["id"]: x for x in data["lines"]}
    topics = board.get("topics", [])
    by_id = {t["id"]: t for t in topics}
    dropped = []
    used = set()
    not_checked = []        # draft pins that a fact needs: to be checked first

    def fly(pid):
        return (pdir / "3d" / pid / "fly.mp4").exists()

    def prepare(topic):
        """Facts of a topic that may be said, in order. Others are noted in `dropped`."""
        out = []
        for fid in topic.get("facts", []):
            f = facts.get(fid)
            if f is None:
                dropped.append(f"{fid}: not in data.json")
            elif fid in used:
                continue                      # said in an earlier chapter: each fact once
            elif f.get("how_sure", "not sure") not in SAYABLE:
                dropped.append(f"{fid}: not sure, so not said ({f['text'][:50]})")
            elif any(p not in pins for p in f.get("pins", [])):
                dropped.append(f"{fid}: names a pin that does not exist")
            elif any(pins[p].get("draft") for p in f.get("pins", [])):
                bad = [pins[p]["name"] for p in f["pins"] if pins[p].get("draft")]
                dropped.append(f"{fid}: names a place not checked yet ({', '.join(bad)})")
                not_checked.extend(p for p in f["pins"] if pins[p].get("draft") and p not in not_checked)
            else:
                used.add(fid)
                out.append(fid)
        return out

    # ---- chapters in order ----
    chapters = []        # {title, topic ids, facts, core}

    RANK = {"core": 0, "high": 1, "normal": 2, "low": 3}

    def add_chapter(title, tops, core):
        fl, prio = [], {}
        for t in tops:
            for fid in prepare(t):
                fl.append(fid)
                prio[fid] = RANK.get(t.get("priority", "core" if t.get("lens") == "core" else "normal"), 2)
        chapters.append({"title": title, "topics": tops, "facts": fl, "core": core, "prio": prio})

    # Other core topics (the ones Claude adds for this place) join one of the three core chapters:
    # the one named in the topic's "chapter" key, else "Inside".
    core_ids = [tid for tid, _ in CORE]
    extra = {tid: [] for tid in core_ids}
    for t in topics:
        if t.get("lens", "core") == "core" and t["id"] not in core_ids:
            extra[t.get("chapter") if t.get("chapter") in extra else "t_inside"].append(t)
    for tid, title in CORE:
        tops = ([by_id[tid]] if tid in by_id else []) + extra[tid]
        if tops:
            add_chapter(title, tops, True)
    lenses = list(board.get("lenses", []))
    for t in topics:
        if t.get("lens") not in lenses + ["core"]:
            lenses.append(t.get("lens", "core"))
    for lens in lenses:
        tops = [t for t in topics if t.get("lens") == lens]
        if tops:
            add_chapter(lens.replace("_", " ").capitalize(), tops, False)

    # ---- still not known ----
    open_topics = []
    for t in topics:
        if t.get("status") in ("open", "not found"):
            sayable_left = [f for f in t.get("facts", []) if f in facts and facts[f].get("how_sure") in SAYABLE]
            open_topics.append((t, bool(sayable_left)))
    questions = []
    for t, partly in open_topics:
        q = t.get("question", t["id"]).strip()
        questions.append(("Not fully known yet: " if partly else "Still open: ") + q)
    for p in not_checked:
        questions.append(f"We still need to check: {pins[p]['name']}.")
    if len(questions) > MAX_QUESTIONS:
        dropped += [f"question: {q}" for q in questions[MAX_QUESTIONS:]]
        questions = questions[:MAX_QUESTIONS]
    draft_show = []
    for t, _ in open_topics:
        for pid in t.get("pins", []):
            if pid in pins and pins[pid].get("draft") and pid not in draft_show:
                draft_show.append(pid)
    for pid in not_checked:
        if pid not in draft_show:
            draft_show.append(pid)

    # ---- length: drop the least important facts first ----
    def secs():
        w = sum(words_of(facts[f]["text"], facts[f]["how_sure"]) for c in chapters for f in c["facts"])
        w += sum(len(q.split()) for q in questions) + (6 if questions else 0)
        steps = sum(max(1, len(c["facts"])) for c in chapters) + len(questions) + 1
        n = len([c for c in chapters if c["facts"]]) + (1 if questions else 0)
        return w / WPS + steps * STEP_SECS + n * CHAPTER_SECS + FIXED_SECS

    # Every chapter keeps at least one fact. Among the rest, the lowest priority goes first
    # (low, then normal, then high, then core), and within that the last fact of the latest chapter.
    limit = a.max_min * 60
    while secs() > limit:
        cands = [(max(c["prio"].get(f, 2) for f in c["facts"]), len(c["facts"]), ci, c)
                 for ci, c in enumerate(chapters) if len(c["facts"]) > 1]
        if cands:
            # lowest priority first; at the same priority, the fullest chapter gives one up (keeps chapters balanced)
            rank, _, _, c = max(cands, key=lambda x: (x[0], x[1], x[2]))
            fid = max(reversed(c["facts"]), key=lambda f: c["prio"].get(f, 2))
            c["facts"].remove(fid)
            dropped.append(f"{fid}: too long for {a.max_min:g} min ({facts[fid]['text'][:50]})")
        else:
            if len(questions) > 2:
                dropped.append(f"question: {questions.pop()}")
            else:
                break

    # ---- chapter list ----
    out_chapters = []
    # drafts (not checked yet, e.g. every road osm_parts pulled) never go in a video
    where_areas = [i for i, x in areas.items() if x.get("how_sure") in SAYABLE and not x.get("draft")][:2]
    entry_lines = [i for i, x in lines.items() if x.get("kind") in LINE_KINDS and x.get("how_sure") in SAYABLE
                   and not x.get("draft")][:3]
    for c in chapters:
        if not c["facts"]:
            continue
        show, no_photo, places = [], [], []

        def add_show(i):
            if i not in show:
                show.append(i)

        tids = [t["id"] for t in c["topics"]]
        if "t_where" in tids:
            for i in where_areas:
                add_show(i)
                places.append(areas[i])
        if "t_getting_in" in tids:
            for i in entry_lines:
                add_show(i)
                places.append(lines[i])
        for t in c["topics"]:
            for pid in t.get("pins", []):
                if pid in pins and not pins[pid].get("draft"):
                    add_show(pid)
        for fid in c["facts"]:
            for pid in facts[fid].get("pins", []):
                add_show(pid)
                if not pins[pid].get("photos") and pid not in no_photo:
                    no_photo.append(pid)
        if not show:
            # nothing of its own to show: keep the camera on the place itself (its outline)
            for i in where_areas:
                add_show(i)
                places.append(areas[i])
        shown_pins = [i for i in show if i in pins]
        places += [pins[i] for i in shown_pins]
        clip_pins = [i for i in shown_pins if fly(i)]      # every place here with a street 3D copy
        clip_pin = clip_pins[0] if clip_pins else None
        if clip_pin:
            view = "street"
        elif not places or all(p.get("how_sure", "not sure") == "not sure" for p in places):
            view = "flat"
        else:
            view = "3d"
        ch = {"title": f"{len(out_chapters) + 1}. {c['title']}", "show": show, "say": c["facts"], "view": view}
        if clip_pin:
            ch["clip"] = f"3d/{clip_pin}/fly.mp4"
            ch["clips"] = {p: f"3d/{p}/fly.mp4" for p in clip_pins}
        if no_photo:
            ch["allow_no_photo"] = no_photo
        out_chapters.append(ch)
    if questions:
        say_text = ["Some things are still not known."] + questions
        out_chapters.append({"title": f"{len(out_chapters) + 1}. Still not known", "show": draft_show, "say": [],
                             "say_text": say_text, "view": "flat", "allow_drafts": True})
    if not out_chapters:
        die("Nothing to say yet: no sure or likely facts and no open questions in the board.")

    video = {"title": project.get("title", project["name"]), "set": "story", "buildings3d": True,
             "voice": project.get("voice", "Samantha"), "rate": project.get("rate", 175), "chapters": out_chapters}
    (pdir / "videos").mkdir(exist_ok=True)
    save_json(pdir / "videos" / f"{a.video}.json", video)

    # each fact once: the same check as tools/check_repeats.py
    import check_repeats
    v = check_repeats.load_video(pdir, a.video)
    reps, _ = check_repeats.find_repeats([v])
    if reps:
        die("Repeats found: " + "; ".join(reps))

    write_summary(pdir, project, board, data, topics, facts, pins, questions)

    print(f"wrote {pdir / 'videos' / (a.video + '.json')}: {len(out_chapters)} chapter(s), about {secs() / 60:.1f} min")
    for ch in out_chapters:
        print(f"  {ch['title']:28} view={ch['view']:6} facts={len(ch['say'])} show={len(ch['show'])}")
    if dropped:
        print("Left out:")
        for d in dropped:
            print("  -", d)
    print(f"wrote {pdir / 'summary.md'}")
    print(f"next: python3 tools/make_story.py {a.project} {a.video}")


def write_summary(pdir, project, board, data, topics, facts, pins, questions):
    date = board.get("date") or ""
    if not date:
        d = project.get("dates", {})
        date = d.get("from", "") + (f" to {d['to']}" if d.get("to") and d.get("to") != d.get("from") else "")
    # One page: found facts (sure / likely) per topic, a short "not sure" line, plain gaps, sources by link.
    import re
    L = [f"# {board.get('place') or project.get('title', project['name'])}", "",
         f"**Purpose:** {board.get('purpose') or 'not given'} | **Date:** {date or 'not given'} | "
         f"**Marks:** (sure) two sides agree, (likely) one good source", ""]
    links = []

    def src_of(f):
        s = f.get("source") or ""
        for u in re.findall(r"https?://[^\s,;)]+", s):
            u = re.sub(r"[&?]t=\d+s?$", "", u)
            if u not in links:
                links.append(u)
        return s

    L += ["## What we found", ""]
    seen = set()
    for t in topics:
        fl = [facts[f] for f in t.get("facts", []) if f in facts and f not in seen]
        good = [f for f in fl if f.get("how_sure") in SAYABLE]
        weak = [f for f in fl if f.get("how_sure") not in SAYABLE]
        seen.update(f["id"] for f in fl)
        if not good and not weak:
            continue
        L.append(f"**{t.get('question', t['id'])}**")
        for f in good:
            src_of(f)
            L.append(f"- {f['text']} ({f['how_sure']})")
        if weak:
            for f in weak:
                src_of(f)
            L.append("- Not sure yet: " + " / ".join(f["text"] for f in weak))
        L.append("")
    L += ["## Not found yet", ""]
    openq = [t for t in topics if t.get("status") in ("open", "not found")]
    for t in openq:
        searched = (t.get("note") or "").split("|")[0].strip()
        L.append(f"- {t.get('question', t['id'])}" + (f" ({searched})" if searched else ""))
    if not openq:
        L.append("- Nothing open on the board.")
    drafts = [p["name"] for p in data["pins"] if p.get("draft")]
    if drafts:
        L.append(f"- Places not checked yet: {', '.join(drafts[:8])}" + (f" and {len(drafts) - 8} more" if len(drafts) > 8 else "") + ".")
    L.append("")
    for f in data["facts"]:
        src_of(f)
    for p in data["pins"]:
        for s in p.get("sources", []):
            if s.get("url"):
                src_of({"source": s["url"]})
    L += ["## Sources", ""]
    L += [f"- {u}" for u in links[:20]] or ["- none with a link"]
    if len(links) > 20:
        L.append(f"- and {len(links) - 20} more (in data.json)")
    L.append("- Positions: OpenStreetMap contributors and Google Maps; full source of every fact in data.json.")
    L.append("")
    rounds = board.get("rounds")
    if rounds:
        L.append("**Research rounds:** " + "; ".join(
            f"{r.get('n')}: {r.get('started')}-{r.get('ended') or 'running'}, {r.get('searches', 0)} searches"
            for r in rounds if isinstance(r, dict)))
        L.append("")
    (pdir / "summary.md").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
