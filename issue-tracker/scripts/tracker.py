#!/usr/bin/env python3
"""
tracker.py - the issue-tracker plugin's ticket tool.

ORDERING RULE (the contract; the code below only follows it):
  Every ticket list on the board is sorted by
    1. priority: P0 first, then P1, P2, P3;
    2. then by how many OPEN tickets list it in their depends_on, most first;
    3. then oldest first, by the number at the end of its id (SM-9 before SM-10).
  "Ready to pick up" uses the same order, keeping only todo tickets whose
  dependencies are all closed as done. This order describes; it does not decide
  what gets worked on. The user does that.

BUILD RULE:
  BOARD.md is always rebuilt in full from open/*.json and meta.json. It is never
  patched. The output depends only on those files, never on the clock, so two
  builds with no ticket change produce identical files. Every command that
  changes a ticket or meta.json ends with a full rebuild.

USAGE (TRACKER is the .tracker folder):
  build                         rebuild BOARD.md, print a short status
  list                          rebuild, then one line per open ticket
  show ID                       print one ticket (open or closed), readable
  search WORDS...               find tickets, open and closed, containing all words
  newid [N]                     reserve the next N ids (bumps next_id), print them
  start ID                      the user is working on ID
  close ID done|wont_do "text"  close with a one-line resolution
  set ID FIELD VALUE [...]      title, description, priority, type, status, blocked_reason
  add ID FIELD VALUE            labels, depends_on, acceptance
  remove ID FIELD VALUE         labels, depends_on, acceptance (index or exact text)
  note ID "text"                append a dated note
  lesson "text"                 append a lesson to meta.json
  lesson-rm N                   remove lesson number N (1-based, as printed)
"""
import json, os, re, sys
from datetime import datetime
from pathlib import Path

PRI = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}
TYPES = {"feature", "bug", "task", "chore", "spike"}
STATUSES = {"backlog", "todo", "in_progress", "blocked", "done", "wont_do"}
RECENT_MAX, LESSONS_MAX, READY_SHOWN, SEARCH_MAX = 10, 15, 5, 20
SET_FIELDS = {"title", "description", "priority", "type", "status", "blocked_reason"}
LIST_FIELDS = {"labels", "depends_on", "acceptance"}
TEXT_FIELDS = ("title", "description", "why", "resolution", "blocked_reason")


def die(msg):
    print("ERROR: " + msg)
    sys.exit(1)


def num(tid):
    m = re.search(r"(\d+)$", tid)
    return int(m.group(1)) if m else 0


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def save(p, obj):
    tmp = Path(str(p) + ".tmp")
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(obj, indent=2, ensure_ascii=False) + "\n")
    os.replace(tmp, p)


def now():
    return datetime.now().strftime("%Y-%m-%dT%H:%M")


def cell(s):
    return str(s or "").replace("|", "\\|").replace("\n", " ").strip()


def find(root, tid):
    for folder in ("open", "closed"):
        p = root / folder / f"{tid}.json"
        if p.exists():
            return p, folder
    return None, None


def open_ticket(root, tid):
    p = root / "open" / f"{tid}.json"
    if not p.exists():
        die(f"{tid} is not an open ticket" + (" (it is closed)" if (root / "closed" / f"{tid}.json").exists() else ""))
    return p, load(p)


def stamp(t, event):
    t["updated"] = now()
    t.setdefault("history", []).append({"at": t["updated"], "event": event})


# ---------------------------------------------------------------- board

def read_state(root):
    meta = load(root / "meta.json")
    tickets = {}
    for p in sorted((root / "open").glob("*.json")):
        t = load(p)
        tickets[t["id"]] = t
    unblocks = {i: 0 for i in tickets}
    for t in tickets.values():
        for d in t.get("depends_on") or []:
            if d in unblocks:
                unblocks[d] += 1
    closed = {}

    def dep_state(d):
        if d in tickets:
            return "open"
        if d not in closed:
            p = root / "closed" / f"{d}.json"
            closed[d] = load(p).get("status") if p.exists() else "missing"
        return closed[d]

    order = sorted(tickets.values(),
                   key=lambda t: (PRI.get(t.get("priority"), 9), -unblocks[t["id"]], num(t["id"]), t["id"]))
    return meta, tickets, order, unblocks, dep_state


def waiting_on(t, dep_state):
    out = []
    for d in t.get("depends_on") or []:
        s = dep_state(d)
        if s != "done":
            label = "won't do" if s == "wont_do" else s
            out.append(d if s == "open" else f"{d} ({label})")
    return out


def capped(items, n):
    return ", ".join(items[:n]) + (f" (+{len(items) - n} more)" if len(items) > n else "")


def render(root, quiet=False, brief=False):
    """Rebuild BOARD.md. brief=True keeps the printed status short (session start)."""
    meta, tickets, order, unblocks, dep_state = read_state(root)
    by = lambda st: [t for t in order if t.get("status") == st]
    todo, blocked, backlog, prog = by("todo"), by("blocked"), by("backlog"), by("in_progress")
    ready = [t for t in todo if not waiting_on(t, dep_state)]
    cur = tickets.get(meta.get("current")) or (prog[0] if prog else None)

    stamps = [t.get(k) for t in tickets.values() for k in ("updated", "created")]
    stamps += [r.get("closed") for r in meta.get("recent_closed") or []]
    stamps = [s for s in stamps if s]
    when = max(stamps).replace("T", " ")[:16] if stamps else "-"

    L = [f"# {meta.get('project', 'Project')} - Board",
         f"_Updated {when} · {meta.get('closed_count', 0)} closed · {len(tickets)} open_", ""]
    L.append(f"**▶ Now:** {cur['id']} - {cur['title']} ({cur.get('priority')})" if cur
             else "**▶ Now:** nothing in progress")
    if ready:
        shown = " · ".join(f"{t['id']} {t['title']}" for t in ready[:READY_SHOWN])
        more = f" · +{len(ready) - READY_SHOWN} more" if len(ready) > READY_SHOWN else ""
        L.append(f"**Ready to pick up:** {shown}{more}")
    L.append("")

    def table(title, head, rows):
        if rows:
            L.extend([f"## {title}", "| " + " | ".join(head) + " |", "|" + "|".join("---" for _ in head) + "|"])
            L.extend("| " + " | ".join(cell(c) for c in r) + " |" for r in rows)
            L.append("")

    table("🚧 Blocked", ["ID", "P", "Title", "Why"],
          [[t["id"], t.get("priority"), t["title"], t.get("blocked_reason")] for t in blocked])
    table("📋 To do", ["ID", "P", "Title", "Waiting on"],
          [[t["id"], t.get("priority"), t["title"], ", ".join(waiting_on(t, dep_state)) or "-"] for t in todo])
    table("🗂 Backlog", ["ID", "P", "Title"], [[t["id"], t.get("priority"), t["title"]] for t in backlog])
    table("✅ Recently closed", ["ID", "Title", "Resolution"],
          [[r.get("id"), r.get("title"), r.get("resolution")] for r in (meta.get("recent_closed") or [])[:RECENT_MAX]])
    if meta.get("lessons"):
        L.append("## 🧠 Lessons learned")
        L.extend(f"- {cell(x)}" for x in meta["lessons"])
        L.append("")

    with open(root / "BOARD.md", "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L).rstrip("\n") + "\n")

    if not quiet:
        print(f"BOARD.md rebuilt: {len(tickets)} open, {meta.get('closed_count', 0)} closed")
        print("Now: " + (f"{cur['id']} {cur['title']} ({cur.get('priority')})" if cur else "nothing in progress"))
        if brief:
            print("Ready: " + (capped([t["id"] for t in ready], READY_SHOWN) or "none"))
            if blocked:
                print("Blocked: " + capped([t["id"] for t in blocked], READY_SHOWN))
        else:
            print("Ready: " + (", ".join(t["id"] for t in ready) or "none"))
            if blocked:
                print("Blocked: " + ", ".join(f"{t['id']} ({t.get('blocked_reason') or 'no reason given'})" for t in blocked))
    warn = []
    if len(prog) > 1:
        warn.append("more than one ticket in_progress: " + ", ".join(t["id"] for t in prog))
    if meta.get("current") and meta["current"] not in tickets:
        warn.append(f"meta.current {meta['current']} is not an open ticket")
    if len(meta.get("lessons") or []) > LESSONS_MAX:
        warn.append(f"{len(meta['lessons'])} lessons (keep {LESSONS_MAX}): merge or remove with lesson-rm")
    for t in order:
        tid = t["id"]
        if t.get("status") in ("done", "wont_do"):
            warn.append(f"{tid} is {t['status']} but still in open/ (use close)")
        if t.get("status") not in STATUSES:
            warn.append(f"{tid} has unknown status {t.get('status')!r}")
        if t.get("priority") not in PRI:
            warn.append(f"{tid} has unknown priority {t.get('priority')!r}")
        if not (t.get("why") or "").strip():
            warn.append(f"{tid} has no why")
        for d in t.get("depends_on") or []:
            s = dep_state(d)
            if s in ("missing", "wont_do"):
                warn.append(f"{tid} depends on {d}, which is " + ("closed as won't do" if s == "wont_do" else "missing"))
    shown = warn[:READY_SHOWN] if brief else warn
    for w in shown:
        print("WARNING: " + w)
    if len(warn) > len(shown):
        print(f"WARNING: +{len(warn) - len(shown)} more; run build to see them all")
    return order, unblocks, dep_state


# ---------------------------------------------------------------- commands

def cmd_list(root, args):
    order, unblocks, dep_state = render(root)
    print("--- open tickets, board order ---")
    for t in order:
        w = waiting_on(t, dep_state)
        extra = (f"  waits:{','.join(w)}" if w else "") + (f"  unblocks:{unblocks[t['id']]}" if unblocks[t["id"]] else "")
        labels = f"  [{','.join(t['labels'])}]" if t.get("labels") else ""
        print(f"{t['id']}  {t.get('priority')}  {t.get('status')}  {t['title']}{labels}{extra}")


def cmd_show(root, args):
    if len(args) != 1:
        die("usage: show ID")
    p, folder = find(root, args[0])
    if not p:
        die(f"no ticket {args[0]}")
    t = load(p)
    print(f"{t['id']} [{t.get('status')}] {t.get('priority')} {t.get('type', '')} - {t.get('title')}" + ("  (closed)" if folder == "closed" else ""))
    for k in ("description", "blocked_reason", "resolution"):
        if t.get(k):
            print(f"{k}: {t[k]}")
    for k in ("depends_on", "labels"):
        if t.get(k):
            print(f"{k}: {', '.join(t[k])}")
    if t.get("acceptance"):
        print("acceptance:")
        for i, a in enumerate(t["acceptance"], 1):
            print(f"  {i}. {a}")
    print("why:\n  " + (t.get("why") or "(none)").replace("\n", "\n  "))
    if t.get("notes"):
        print("notes:")
        for n in t["notes"]:
            print(f"  {n.get('at', '')}  {n.get('text', '')}")
    print(f"created {t.get('created', '-')}, updated {t.get('updated', '-')}")


def cmd_search(root, args):
    if not args:
        die("usage: search WORDS...")
    words = [w.lower() for w in args]
    hits = []
    for folder in ("open", "closed"):
        for p in (root / folder).glob("*.json"):
            t = load(p)
            parts = [(k, str(t.get(k) or "")) for k in TEXT_FIELDS]
            parts += [("labels", " ".join(t.get("labels") or [])), ("acceptance", " | ".join(t.get("acceptance") or []))]
            parts += [("note", n.get("text", "")) for n in t.get("notes") or []]
            blob = " ".join(v for _, v in parts).lower()
            if all(w in blob for w in words):
                where, snip = "", ""
                for k, v in parts:
                    i = v.lower().find(words[0])
                    if i >= 0:
                        s = max(0, i - 50)
                        where, snip = k, ("…" if s else "") + v[s:i + 70].replace("\n", " ") + ("…" if i + 70 < len(v) else "")
                        break
                hits.append((folder != "open", -num(t["id"]), t, where, snip))
    hits.sort(key=lambda h: (h[0], h[1]))
    print(f"{len(hits)} match(es) for {' '.join(args)!r}")
    for _, _, t, where, snip in hits[:SEARCH_MAX]:
        print(f"{t['id']} [{t.get('status')}] {t.get('priority')} {t.get('title')}")
        if where not in ("title", ""):
            print(f"    {where}: {snip}")
    if len(hits) > SEARCH_MAX:
        print(f"... +{len(hits) - SEARCH_MAX} more; narrow the search")


def cmd_newid(root, args):
    n = int(args[0]) if args else 1
    meta = load(root / "meta.json")
    start = meta.get("next_id", 1)
    prefix = meta.get("prefix")
    if not prefix:
        ids = [p.stem for f in ("open", "closed") for p in (root / f).glob("*.json")]
        m = re.match(r"(.*?)(\d+)$", ids[0]) if ids else None
        prefix = m.group(1) if m else "ISS-"
    meta["next_id"] = start + n
    save(root / "meta.json", meta)
    print(" ".join(f"{prefix}{start + i}" for i in range(n)))


def cmd_start(root, args):
    if len(args) != 1:
        die("usage: start ID")
    tid = args[0]
    p, t = open_ticket(root, tid)
    for q in (root / "open").glob("*.json"):
        o = load(q)
        if o["id"] != tid and o.get("status") == "in_progress":
            o["status"] = "todo"
            stamp(o, f"in_progress -> todo (user switched to {tid})")
            save(q, o)
            print(f"{o['id']} moved back to todo")
    stamp(t, f"{t.get('status')} -> in_progress")
    t["status"] = "in_progress"
    save(p, t)
    meta = load(root / "meta.json")
    meta["current"] = tid
    save(root / "meta.json", meta)
    render(root)


def cmd_close(root, args):
    if len(args) != 3 or args[1] not in ("done", "wont_do"):
        die('usage: close ID done|wont_do "one-line resolution"')
    tid, status, resolution = args
    src, t = open_ticket(root, tid)
    stamp(t, f"{t.get('status')} -> {status}")
    t["status"], t["resolution"] = status, resolution
    (root / "closed").mkdir(exist_ok=True)
    save(root / "closed" / f"{tid}.json", t)
    src.unlink()
    meta = load(root / "meta.json")
    meta["closed_count"] = meta.get("closed_count", 0) + 1
    rc = [r for r in meta.get("recent_closed") or [] if r.get("id") != tid]
    rc.insert(0, {"id": tid, "title": t["title"], "status": status, "resolution": resolution, "closed": t["updated"]})
    meta["recent_closed"] = rc[:RECENT_MAX]
    if meta.get("current") == tid:
        meta["current"] = None
    save(root / "meta.json", meta)
    render(root)


def cmd_set(root, args):
    if len(args) < 3 or len(args) % 2 == 0:
        die("usage: set ID FIELD VALUE [FIELD VALUE ...]")
    tid, pairs = args[0], list(zip(args[1::2], args[2::2]))
    p, t = open_ticket(root, tid)
    for field, value in pairs:
        if field == "why":
            die("why is not set from the command line: open the ticket file, read the current why, and edit it")
        if field not in SET_FIELDS:
            die(f"set accepts {', '.join(sorted(SET_FIELDS))}; use add/remove for {', '.join(sorted(LIST_FIELDS))}")
        if field == "priority" and value not in PRI:
            die("priority must be P0, P1, P2 or P3")
        if field == "type" and value not in TYPES:
            die("type must be one of " + ", ".join(sorted(TYPES)))
        if field == "status":
            if value == "in_progress":
                die("use start ID, so current stays right")
            if value in ("done", "wont_do"):
                die("use close ID done|wont_do \"resolution\"")
            if value not in STATUSES:
                die("status must be backlog, todo or blocked here")
        old = t.get(field)
        t[field] = value
        if field == "status" and old != value:
            stamp(t, f"{old} -> {value}")
            if value != "blocked":
                t["blocked_reason"] = None
    t["updated"] = now()
    save(p, t)
    if t.get("status") == "blocked" and not t.get("blocked_reason"):
        print(f"WARNING: {tid} is blocked with no blocked_reason")
    meta = load(root / "meta.json")
    if meta.get("current") == tid and t.get("status") != "in_progress":
        meta["current"] = None
        save(root / "meta.json", meta)
    render(root)


def reaches(root, start, target, seen=None):
    """True if start depends (directly or through open tickets) on target."""
    seen = seen or set()
    if start == target:
        return True
    if start in seen:
        return False
    seen.add(start)
    p = root / "open" / f"{start}.json"
    if not p.exists():
        return False
    return any(reaches(root, d, target, seen) for d in load(p).get("depends_on") or [])


def cmd_add_remove(root, args, adding):
    if len(args) != 3 or args[1] not in LIST_FIELDS:
        die(f"usage: {'add' if adding else 'remove'} ID {'|'.join(sorted(LIST_FIELDS))} VALUE")
    tid, field, value = args
    p, t = open_ticket(root, tid)
    items = list(t.get(field) or [])
    if adding:
        if field == "depends_on":
            if value == tid:
                die("a ticket can't depend on itself")
            if not find(root, value)[0]:
                die(f"no ticket {value}")
            if reaches(root, value, tid):
                die(f"{value} already depends on {tid}; that would make a cycle")
        if value in items:
            die(f"{tid} already has {value} in {field}")
        items.append(value)
        event = f"added {field}: {value}"
    else:
        if field == "acceptance" and value.isdigit() and 1 <= int(value) <= len(items):
            value = items[int(value) - 1]
        if value not in items:
            die(f"{value!r} is not in {tid}.{field}")
        items.remove(value)
        event = f"removed {field}: {value}"
    t[field] = items
    if field == "depends_on":
        stamp(t, event)
    else:
        t["updated"] = now()
    save(p, t)
    render(root)


def cmd_note(root, args):
    if len(args) != 2:
        die('usage: note ID "text"')
    p, folder = find(root, args[0])
    if not p:
        die(f"no ticket {args[0]}")
    t = load(p)
    t.setdefault("notes", []).append({"at": now(), "text": args[1]})
    if folder == "open":
        t["updated"] = now()
    save(p, t)
    print(f"note added to {args[0]}" + (" (closed ticket)" if folder == "closed" else ""))
    if folder == "open":
        render(root, quiet=True)


def cmd_lesson(root, args):
    if len(args) != 1:
        die('usage: lesson "text"')
    meta = load(root / "meta.json")
    meta.setdefault("lessons", []).append(args[0])
    save(root / "meta.json", meta)
    render(root, quiet=True)
    if len(meta["lessons"]) > LESSONS_MAX:
        print("Lessons (merge or drop one with lesson-rm N):")
        for i, x in enumerate(meta["lessons"], 1):
            print(f"  {i}. {x}")
    else:
        print(f"lesson added ({len(meta['lessons'])}/{LESSONS_MAX})")


def cmd_lesson_rm(root, args):
    meta = load(root / "meta.json")
    lessons = meta.get("lessons") or []
    if len(args) != 1 or not args[0].isdigit() or not 1 <= int(args[0]) <= len(lessons):
        die(f"usage: lesson-rm N (1..{len(lessons)})")
    gone = lessons.pop(int(args[0]) - 1)
    save(root / "meta.json", meta)
    render(root, quiet=True)
    print(f"removed lesson: {gone}")


COMMANDS = {
    "build": lambda r, a: render(r), "list": cmd_list, "show": cmd_show, "search": cmd_search,
    "newid": cmd_newid, "start": cmd_start, "close": cmd_close, "set": cmd_set,
    "add": lambda r, a: cmd_add_remove(r, a, True), "remove": lambda r, a: cmd_add_remove(r, a, False),
    "note": cmd_note, "lesson": cmd_lesson, "lesson-rm": cmd_lesson_rm,
}


def main(argv):
    if len(argv) < 3 or argv[2] not in COMMANDS:
        print(__doc__)
        sys.exit(1)
    root = Path(argv[1])
    if not (root / "meta.json").exists():
        die(f"{root} has no meta.json; is this the .tracker folder?")
    (root / "open").mkdir(exist_ok=True)
    (root / "closed").mkdir(exist_ok=True)
    COMMANDS[argv[2]](root, argv[3:])


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    main(sys.argv)
