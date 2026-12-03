#!/usr/bin/env python3
"""The research board: what is known about a place, and what is still missing.

The board lives in projects/NAME/research_board.json. Research goes in rounds. Before each round,
look at the gaps; after it, write down how many searches it took. Stop when the gaps are closed
or the budget is used up.

    python3 tools/research_board.py init PROJECT --place "..." [--purpose "..."] [--date YYYY-MM-DD]
                                    [--lenses traffic,safety] [--budget-rounds 3]
                                    [--budget-searches 60] [--budget-minutes 30]
    python3 tools/research_board.py add PROJECT --id t_parking --lens traffic --question "Where can cars park?"
                                    [--priority high|normal|low]
    python3 tools/research_board.py link PROJECT --topic t_parking --fact f_parking [--pin p_lot]
    python3 tools/research_board.py mark PROJECT --topic t_parking --not-found --note "searched: news, official site"
    python3 tools/research_board.py mark PROJECT --topic t_parking --reopen
    python3 tools/research_board.py round PROJECT --start
    python3 tools/research_board.py round PROJECT --end --searches 14 --note "parking and gates"
    python3 tools/research_board.py show PROJECT [--json]
    python3 tools/research_board.py gaps PROJECT

init adds three core topics: where exactly it is, how you get in, and what is inside.
A topic's status is worked out from the facts linked to it in data.json, never typed:
  checked     at least one linked fact is "sure"
  likely      linked facts are "likely" at best
  open        no linked fact, or only "not sure" ones
  not found   marked by hand after an honest search (say what was searched in --note);
              a later "likely" or "sure" fact wins over it.
"""
import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import die, load_data, load_json, project_dir, save_json  # noqa: E402

CORE = [
    ("t_where", "Where exactly is it?"),
    ("t_getting_in", "How do you get in (gates, entries, opening times)?"),
    ("t_inside", "What is inside (main parts)?"),
]
PRIORITY = {"core": 0, "high": 1, "normal": 2, "low": 3}
STATUS_ORDER = ["open", "likely", "not found", "checked"]


def board_path(pdir):
    return pdir / "research_board.json"


def load_board(pdir):
    p = board_path(pdir)
    if not p.exists():
        die(f"No research board yet. Start one: python3 tools/research_board.py init {pdir.name} --place \"...\"")
    return load_json(p)


def now_hm():
    return datetime.now().strftime("%H:%M")


def minutes_between(a, b):
    ha, ma = map(int, a.split(":"))
    hb, mb = map(int, b.split(":"))
    d = (hb * 60 + mb) - (ha * 60 + ma)
    return d + 24 * 60 if d < 0 else d   # a round that ran past midnight


def find_topic(board, tid):
    for t in board["topics"]:
        if t["id"] == tid:
            return t
    die(f"No topic '{tid}'. Topics: " + ", ".join(t["id"] for t in board["topics"]))


def compute_status(topic, facts_by_id):
    sure = [facts_by_id[f].get("how_sure") for f in topic.get("facts", []) if f in facts_by_id]
    if "sure" in sure:
        return "checked"
    if "likely" in sure:
        return "likely"
    if topic.get("status") == "not found":
        return "not found"
    return "open"


def refresh(board, pdir):
    """Work out every topic's status from data.json. Returns the list of missing fact ids."""
    data = load_data(pdir)
    facts = {f["id"]: f for f in data["facts"] if "id" in f}
    missing = []
    for t in board["topics"]:
        t["status"] = compute_status(t, facts)
        missing += [f for f in t.get("facts", []) if f not in facts]
    return missing


def budget_left(board):
    b = board.get("budget", {})
    rounds = board.get("rounds", [])
    used_searches = sum(r.get("searches", 0) for r in rounds)
    used_min = 0
    for r in rounds:
        if r.get("started"):
            used_min += minutes_between(r["started"], r.get("ended") or now_hm())
    left = {
        "rounds": b.get("rounds", 0) - len([r for r in rounds if r.get("ended")]),
        "searches": b.get("searches", 0) - used_searches,
        "minutes": b.get("minutes", 0) - used_min,
    }
    left["used_up"] = [k for k, v in left.items() if v <= 0]
    left["round_running"] = bool(rounds and not rounds[-1].get("ended"))
    return left


def budget_line(board):
    b, left = board.get("budget", {}), budget_left(board)
    text = (f"Budget left: {left['rounds']} of {b.get('rounds', 0)} rounds, "
            f"{left['searches']} of {b.get('searches', 0)} searches, "
            f"{left['minutes']} of {b.get('minutes', 0)} minutes.")
    if left["round_running"]:
        text += f" Round {board['rounds'][-1]['n']} is running."
    if left["used_up"]:
        text += "\nSTOP: the budget is used up (" + ", ".join(left["used_up"]) + "). Write down what is still open."
    return text


def sorted_topics(topics):
    order = {t["id"]: i for i, t in enumerate(topics)}
    return sorted(topics, key=lambda t: (PRIORITY.get(t.get("priority", "normal"), 2), order[t["id"]]))


def counts(board):
    c = {s: 0 for s in STATUS_ORDER}
    for t in board["topics"]:
        c[t["status"]] = c.get(t["status"], 0) + 1
    return c


def topic_line(t):
    extra = []
    if t.get("facts"):
        extra.append(f"{len(t['facts'])} fact(s)")
    if t.get("pins"):
        extra.append(f"{len(t['pins'])} pin(s)")
    if t.get("note"):
        extra.append(t["note"])
    tail = ("  (" + "; ".join(extra) + ")") if extra else ""
    return f"  {t['status']:9}  {t['id']:18} [{t.get('lens', '')}] {t['question']}{tail}"


# ---- commands ----

def cmd_init(a, pdir):
    if board_path(pdir).exists():
        die(f"{board_path(pdir)} already exists. Nothing changed. Use 'add' to add topics.")
    if a.date and not re.match(r"^\d{4}-\d{2}-\d{2}$", a.date):
        die("--date must be YYYY-MM-DD (or leave it out)")
    lenses = [x.strip() for x in (a.lenses or "").split(",") if x.strip()]
    board = {
        "place": a.place, "purpose": a.purpose or "", "date": a.date or "", "lenses": lenses,
        "budget": {"rounds": a.budget_rounds, "searches": a.budget_searches, "minutes": a.budget_minutes},
        "rounds": [],
        "topics": [{"id": tid, "lens": "core", "priority": "core", "question": q, "status": "open",
                    "facts": [], "pins": [], "note": ""} for tid, q in CORE],
    }
    save_json(board_path(pdir), board)
    print(f"Made {board_path(pdir)} with {len(CORE)} core topics.")
    if lenses:
        print("Next: add the questions for each lens (" + ", ".join(lenses) + ") with 'add'.")


def cmd_add(a, pdir):
    board = load_board(pdir)
    if not re.match(r"^t_[a-z0-9_]+$", a.id):
        die("--id must look like t_parking (t_ then small letters, digits, _)")
    if any(t["id"] == a.id for t in board["topics"]):
        die(f"Topic {a.id} is already on the board.")
    lens = a.lens or "general"
    if lens not in board["lenses"] and lens not in ("core", "general"):
        board["lenses"].append(lens)
        print(f"  new lens added: {lens}")
    topic = {"id": a.id, "lens": lens, "priority": a.priority, "question": a.question,
             "status": "open", "facts": [], "pins": [], "note": ""}
    if a.chapter:
        topic["chapter"] = a.chapter    # which core video chapter a core topic joins (default: t_inside)
    board["topics"].append(topic)
    refresh(board, pdir)
    save_json(board_path(pdir), board)
    print(f"Added {a.id}: {a.question}")


def cmd_link(a, pdir):
    board = load_board(pdir)
    t = find_topic(board, a.topic)
    data = load_data(pdir)
    if not a.fact and not a.pin:
        die("Give --fact f_... and/or --pin p_...")
    for fid in a.fact:
        if fid not in {f.get("id") for f in data["facts"]}:
            die(f"No fact '{fid}' in data.json. Add the fact first, then link it.")
        if fid not in t["facts"]:
            t["facts"].append(fid)
    for pid in a.pin:
        if pid not in {p.get("id") for p in data["pins"]}:
            die(f"No pin '{pid}' in data.json. Add the pin first, then link it.")
        if pid not in t["pins"]:
            t["pins"].append(pid)
    refresh(board, pdir)
    save_json(board_path(pdir), board)
    print(f"{t['id']}: now {t['status']} ({len(t['facts'])} fact(s), {len(t['pins'])} pin(s))")


def cmd_mark(a, pdir):
    board = load_board(pdir)
    t = find_topic(board, a.topic)
    if a.not_found == a.reopen:
        die("Give one of --not-found or --reopen")
    if a.not_found:
        if not a.note:
            die('Say what was searched: --note "searched: news, official site, maps"')
        t["status"] = "not found"
        t["note"] = a.note
    else:
        t["status"] = "open"
        if a.note:
            t["note"] = a.note
    refresh(board, pdir)
    save_json(board_path(pdir), board)
    print(f"{t['id']}: {t['status']}")


def cmd_round(a, pdir):
    board = load_board(pdir)
    rounds = board["rounds"]
    if a.start == a.end:
        die("Give one of --start or --end")
    if a.start:
        if rounds and not rounds[-1].get("ended"):
            die(f"Round {rounds[-1]['n']} is still running. End it first (round --end --searches N).")
        left = budget_left(board)
        if left["used_up"]:
            print("WARNING: the budget is used up (" + ", ".join(left["used_up"]) + "). Ask the user before going on.")
        r = {"n": len(rounds) + 1, "started": now_hm(), "ended": "", "searches": 0, "note": a.note or ""}
        rounds.append(r)
        print(f"Round {r['n']} started at {r['started']}.")
    else:
        if not rounds or rounds[-1].get("ended"):
            die("No round is running. Start one with round --start.")
        r = rounds[-1]
        if a.searches is None and not r.get("searches"):
            die("Say how many searches this round took: --searches N")
        # merge_findings.py may already have counted the helpers' searches; --searches N replaces that count.
        r["ended"] = now_hm()
        if a.searches is not None:
            r["searches"] = a.searches
        if a.note:
            r["note"] = a.note
        print(f"Round {r['n']} ended at {r['ended']} ({minutes_between(r['started'], r['ended'])} min, "
              f"{r['searches']} searches).")
    refresh(board, pdir)
    save_json(board_path(pdir), board)
    print(budget_line(board))


def cmd_show(a, pdir):
    board = load_board(pdir)
    missing = refresh(board, pdir)
    save_json(board_path(pdir), board)
    c = counts(board)
    if a.json:
        out = dict(board)
        out["counts"] = c
        out["budget_left"] = budget_left(board)
        out["missing_facts"] = missing
        print(json.dumps(out, indent=1, ensure_ascii=False))
        return
    head = f"Research board: {board['place']}"
    if board.get("purpose"):
        head += f" ({board['purpose']})"
    if board.get("date"):
        head += f", date {board['date']}"
    print(head)
    print(f"{len(board['topics'])} topics: " + ", ".join(f"{c[s]} {s}" for s in STATUS_ORDER if c.get(s)))
    for t in sorted_topics(board["topics"]):
        print(topic_line(t))
    if missing:
        print("WARNING: linked facts missing from data.json: " + ", ".join(sorted(set(missing))))
    print(budget_line(board))


def cmd_gaps(a, pdir):
    board = load_board(pdir)
    refresh(board, pdir)
    save_json(board_path(pdir), board)
    gaps = [t for t in sorted_topics(board["topics"]) if t["status"] == "open"]
    weak = [t for t in sorted_topics(board["topics"]) if t["status"] == "likely"]
    if gaps:
        print(f"{len(gaps)} open topic(s), most important first:")
        for t in gaps:
            print(topic_line(t))
    else:
        print("No open topics.")
    if weak:
        print(f"{len(weak)} topic(s) are only 'likely' (one side). A second side would make them 'checked':")
        for t in weak:
            print(topic_line(t))
    print(budget_line(board))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("init", help="start the board with the 3 core topics")
    p.add_argument("project")
    p.add_argument("--place", required=True)
    p.add_argument("--purpose", default="")
    p.add_argument("--date", default="", help="the visit or event day, YYYY-MM-DD")
    p.add_argument("--lenses", default="", help="comma list, for example traffic,safety")
    p.add_argument("--budget-rounds", type=int, default=3)
    p.add_argument("--budget-searches", type=int, default=60)
    p.add_argument("--budget-minutes", type=int, default=30)

    p = sub.add_parser("add", help="add a topic (a question to answer)")
    p.add_argument("project")
    p.add_argument("--id", required=True, help="t_something")
    p.add_argument("--lens", default="general")
    p.add_argument("--question", required=True)
    p.add_argument("--priority", choices=["high", "normal", "low"], default="normal")
    p.add_argument("--chapter", choices=["t_where", "t_getting_in", "t_inside"],
                   help="for a core topic: which video chapter it joins (default t_inside)")

    p = sub.add_parser("link", help="link facts or pins from data.json to a topic")
    p.add_argument("project")
    p.add_argument("--topic", required=True)
    p.add_argument("--fact", action="append", default=[])
    p.add_argument("--pin", action="append", default=[])

    p = sub.add_parser("mark", help="mark a topic 'not found' after an honest search, or reopen it")
    p.add_argument("project")
    p.add_argument("--topic", required=True)
    p.add_argument("--not-found", action="store_true")
    p.add_argument("--reopen", action="store_true")
    p.add_argument("--note", default="")

    p = sub.add_parser("round", help="start or end a research round")
    p.add_argument("project")
    p.add_argument("--start", action="store_true")
    p.add_argument("--end", action="store_true")
    p.add_argument("--searches", type=int)
    p.add_argument("--note", default="")

    p = sub.add_parser("show", help="the whole board")
    p.add_argument("project")
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("gaps", help="only what is still open, and the budget left")
    p.add_argument("project")

    a = ap.parse_args()
    pdir = project_dir(a.project)
    {"init": cmd_init, "add": cmd_add, "link": cmd_link, "mark": cmd_mark,
     "round": cmd_round, "show": cmd_show, "gaps": cmd_gaps}[a.cmd](a, pdir)


if __name__ == "__main__":
    main()
