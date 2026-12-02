#!/usr/bin/env python3
"""Turn a short chapter list (PROJECT/videos/<video>.json) into the step-by-step story the renderer draws.

    python3 tools/make_story.py PROJECT VIDEO [--allow-drafts]

A chapter list says only WHAT to show and WHICH facts to say. The facts themselves live once, in data.json:
    {"id": "f_gate", "text": "...", "source": "...", "how_sure": "sure", "pins": ["p_gate"]}
Chapter list:
    {"title": "...", "set": "tour", "voice": "Samantha", "rate": 175,
     "chapters": [{"title": "1. The gate", "show": ["p_gate", "l_road", "a_town"], "say": ["f_gate"]}]}

Writes PROJECT/build/<VIDEO>/story.json. Then:  python3 tools/make_audio.py PROJECT VIDEO
                                           and node tools/render/render.mjs PROJECT VIDEO

It stops with a message when:
  - a fact or a shown item does not exist
  - a place named by a fact has no picture (every place needs one)
  - a pin in the video is still a draft (use --allow-drafts only for a test)
  - a fact is already said in another video of the same set (see check_repeats.py)
Facts that are not "sure" are marked by themselves: the voice says "Likely:" or "Not sure:" and a coloured
badge shows. It warns when the video will be longer than 3 minutes: people do not watch long videos.
"""
import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import destination, die, load_data, load_json, project_dir, save_json  # noqa: E402
import check_repeats  # noqa: E402

W, H, FPS = 1920, 1080, 30
CARD_PAD = 700            # room kept on the right for the photo card
LINE_COLOURS = {"road": "#ffffff", "route": "#3b82f6", "walk": "#e879f9", "closed": "#ef4444", "diversion": "#3b82f6",
                "rail": "#facc15", "ring1": "#f43f5e", "ring2": "#facc15", "zone": "#38bdf8"}
SAY_MARK = {"likely": "Likely: ", "not sure": "Not sure: "}
BADGE = {"likely": "Likely: one source only", "not sure": "Not sure: not checked from two sides"}
TAG = {"sure": "Sure", "likely": "Likely", "not sure": "Not sure"}


def merc(lng, lat):
    return (lng + 180) / 360, (1 - math.log(math.tan(math.pi / 4 + lat * math.pi / 360)) / math.pi) / 2


def fit(points, pad):
    """Camera {c: [lng, lat], z, pad} that shows all (lat, lng) points."""
    lats, lngs = [p[0] for p in points], [p[1] for p in points]
    c = [(min(lngs) + max(lngs)) / 2, (min(lats) + max(lats)) / 2]
    x0, y1 = merc(min(lngs), min(lats))
    x1, y0 = merc(max(lngs), max(lats))
    dx, dy = max(x1 - x0, 1e-7), max(y1 - y0, 1e-7)
    aw, ah = W - pad - 360, H - 420
    z = math.log2(min(aw / (dx * 512), ah / (dy * 512)))
    return {"c": [round(c[0], 7), round(c[1], 7)], "z": round(max(3, min(z, 17.3)), 2), "pad": pad}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("video")
    ap.add_argument("--allow-drafts", action="store_true")
    a = ap.parse_args()
    pdir = project_dir(a.project)
    project = load_json(pdir / "project.json")
    data = load_data(pdir)
    video = check_repeats.load_video(pdir, a.video)
    name = video["_name"]

    pins = {p["id"]: p for p in data["pins"]}
    lines = {x["id"]: x for x in data["lines"]}
    areas = {x["id"]: x for x in data["areas"]}
    facts = {f["id"]: f for f in data["facts"]}
    problems = []

    # one video of a set must not repeat a fact of another
    others = [check_repeats.load_video(pdir, str(p)) for p in sorted((pdir / "videos").glob("*.json")) if p.stem != name]
    reps, _ = check_repeats.find_repeats([video] + [o for o in others if o.get("set", "main") == video.get("set", "main")])
    problems += [r for r in reps if name in r.replace("'", " ").replace(",", " ").split()]

    def pin_entry(pid):
        p = pins[pid]
        if p.get("draft") and not a.allow_drafts:
            problems.append(f"pin '{pid}' is still a draft. Check it first (check-place skill).")
        return {"label": p["name"], "kind": p.get("how_sure", "not sure").replace(" ", ""), "at": [p["lng"], p["lat"]],
                "pos": p.get("label_pos", "right")}

    S_pins, S_lines, S_routes, cams, beats = {}, {}, {}, {}, []
    all_points = []

    def add_shape(sid):
        """Lines and areas are both drawn as lines. Returns the points, for the camera."""
        if sid in lines:
            ln = lines[sid]
            pts = ln["coords"]
            colour = ln.get("colour") or LINE_COLOURS.get(ln.get("kind"), "#f59e0b")
        else:
            ar = areas[sid]
            if ar.get("shape") == "circle":
                pts = [destination(tuple(ar["center"]), b, ar["radius"]) for b in range(0, 361, 6)]
            else:
                pts = ar["coords"] + ar["coords"][:1]
            colour = ar.get("colour") or LINE_COLOURS.get(ar.get("kind"), "#f43f5e")
            ln = ar
        st = {"color": colour, "width": 6}
        if ln.get("how_sure", "not sure") != "sure":
            st["dash"] = [2, 1.5]
        S_lines[sid] = st
        S_routes[sid] = {"coords": [[round(p[1], 7), round(p[0], 7)] for p in pts]}
        return [tuple(p) for p in pts]

    photo_sizes = {}

    def photo_for(fact):
        for pid in fact.get("pins", []):
            for ph in pins[pid].get("photos", []):
                f = ph["file"]
                if f not in photo_sizes:
                    try:
                        from PIL import Image
                        w, h = Image.open(pdir / "photos" / f).size
                        photo_sizes[f] = h > w
                    except Exception:
                        problems.append(f"photo '{f}' of pin '{pid}' cannot be opened")
                        photo_sizes[f] = False
                return {"file": f, "cap": pins[pid]["name"], "tag": TAG[pins[pid].get("how_sure", "not sure")],
                        "portrait": photo_sizes[f]}
        return None

    words = 0
    for ci, ch in enumerate(video.get("chapters", [])):
        pts, shown_pins, shown_lines = [], [], []
        for sid in ch.get("show", []):
            if sid in pins:
                S_pins[sid] = pin_entry(sid)
                shown_pins.append(sid)
                pts.append((pins[sid]["lat"], pins[sid]["lng"]))
            elif sid in lines or sid in areas:
                pts += add_shape(sid)
                shown_lines.append(sid)
            else:
                problems.append(f"chapter {ci + 1}: '{sid}' is not a pin, line or area in data.json")
        said = []
        for fid in ch.get("say", []):
            if fid not in facts:
                problems.append(f"chapter {ci + 1}: fact '{fid}' is not in data.json")
                continue
            f = facts[fid]
            for pid in f.get("pins", []):
                if pid not in pins:
                    problems.append(f"fact '{fid}' names pin '{pid}', which does not exist")
                    continue
                if not pins[pid].get("photos"):
                    problems.append(f"fact '{fid}' names '{pins[pid]['name']}' ({pid}), which has no picture. Every place needs one.")
                if pid not in S_pins:
                    S_pins[pid] = pin_entry(pid)
                    shown_pins.append(pid)
                    pts.append((pins[pid]["lat"], pins[pid]["lng"]))
            said.append(f)
        if not pts:
            pts = [tuple(project["centre"])]
        all_points += pts
        has_photo = any(photo_for(f) for f in said if f.get("pins"))
        cams[f"c{ci}"] = fit(pts, CARD_PAD if has_photo else 0)

        for k, f in enumerate(said or [None]):
            b = {"scene": ch.get("title", "")}
            if k == 0:
                if ci > 0:
                    b["clear"] = True
                b.update({"to": f"c{ci}", "move": 4 if ci == 0 else 3,
                          "pins": [{"id": pid, "at": 0.6 + 0.3 * n} for n, pid in enumerate(shown_pins)],
                          "lines": [{"id": lid, "at": 0.4, "draw": 2} for lid in shown_lines]})
            if f:
                sure = f.get("how_sure", "not sure")
                b["say"] = SAY_MARK.get(sure, "") + f["text"]
                words += len(b["say"].split())
                if sure in BADGE:
                    b["badge"] = BADGE[sure]
                b["hi"] = [pid for pid in f.get("pins", []) if pid in pins]
                ph = photo_for(f)
                if ph:
                    b["photo"] = ph
            else:
                b["dur"] = 4
            beats.append(b)

    if not beats:
        die("The chapter list has no chapters.")
    cams["overview"] = fit(all_points, 0)
    cams["overview"]["z"] = round(cams["overview"]["z"] - 1.5, 2)
    beats[0]["cam"] = "overview"
    credits = project.get("credits", [])
    beats.append({"scene": "", "credits": True, "dur": 6})

    if problems:
        print(f"make_story: {len(problems)} problem(s), story NOT written:")
        for p in problems:
            print("  -", p)
        sys.exit(1)

    story = {"title": video.get("title", name), "voice": video.get("voice", project.get("voice", "Samantha")),
             "rate": video.get("rate", project.get("rate", 175)), "fps": FPS, "width": W, "height": H,
             "cams": cams, "pins": S_pins, "lines": S_lines, "routes": S_routes,
             "credits_html": "<h1>Sources and credits</h1>" + "".join(f"<p>{c}</p>" for c in credits),
             "beats": beats}
    out = pdir / "build" / name
    out.mkdir(parents=True, exist_ok=True)
    save_json(out / "story.json", story)
    secs = words / 2.6 + len(beats) * 1.4 + 4 * len(video["chapters"])
    print(f"wrote {out / 'story.json'}: {len(video['chapters'])} chapter(s), {len(beats)} step(s), about {secs / 60:.1f} min")
    if secs > 180:
        print("WARNING: longer than 3 minutes. Split it: people do not watch long videos.")
    print(f"next: python3 tools/make_audio.py {a.project} {name}")


if __name__ == "__main__":
    main()
