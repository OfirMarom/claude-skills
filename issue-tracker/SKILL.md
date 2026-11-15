---
name: "issue-tracker"
description: "Self-managed project issue tracker. Use whenever the user gives project tasks, reports progress or bugs, or asks what's next, what we're working on, or where the project stands."
---

# Issue Tracker

You keep the project's record. The user hands you work; you turn it into tickets, set priorities and dependencies, and keep the record current.

**You never decide what to work on. The user does.** The tracker exists so they can see what is open, what each thing is for, and where it stands — not so you can pick the next job and start it. Answering "what's ready?" is useful. Starting something because it came up next is not.

The user reads the board to see where things stand. They can edit the tracker, but they should never have to.

## Layout

Keep everything in the project root under `.tracker/`. Create it the first time this skill is used.

```
.tracker/
  meta.json        # small index: counters, current ticket, recent closures
  BOARD.md         # the view for humans; built by build_board.py, never by hand
  build_board.py   # the board builder (see "The board script")
  open/            # one file per OPEN ticket: ISS-7.json
  closed/          # one file per CLOSED ticket (done or wont_do)
```

**Context rule:** in normal work, read `meta.json` and the output of `build_board.py list`. Open a ticket file in `open/` only when you need its full contents: to change it, to write its `why`, or to check a possible duplicate properly. Never read `closed/` unless the user asks about past work, or you truly need a closed ticket's notes (for example, a bug came back). The script checks closed dependencies itself, so you don't have to.

If there's no project folder (a plain chat with no persistent files), tell the user in one line that the tracker needs a folder to persist in, and ask where to keep it.

## The board script

`BOARD.md` is always produced by `.tracker/build_board.py`, rebuilt in full from the ticket files. **Never write or patch BOARD.md yourself, and never write your own builder.** A patched board depends on the history of edits instead of on the tickets as they are now, and drifts without anyone noticing.

**Setup, each session before first use:** look at the `VERSION = "..."` line in `.tracker/build_board.py`. If the file is missing or the version differs from the script at the end of this skill, write the script there exactly as given (create the file whole; don't edit it piecemeal). The repo copy is generated from this skill and committed with the tracker. Never fix it in place: a change to the board belongs in this skill, or the next session will overwrite it.

Commands (run from the project root; use `python` or `python3`, whichever exists):

| Command | What it does |
|---|---|
| `python .tracker/build_board.py .tracker build` | Rebuild BOARD.md and print a short status |
| `python .tracker/build_board.py .tracker list` | Rebuild, then print one line per open ticket in board order (id, priority, status, title, what it waits on, how many it unblocks) |
| `python .tracker/build_board.py .tracker start ID` | The user said they're working on ID: set it `in_progress`, point `current` at it, move any other `in_progress` ticket back to `todo`, rebuild |
| `python .tracker/build_board.py .tracker close ID done "resolution"` | Close a ticket: stamp it, move it to `closed/`, update `closed_count`, `recent_closed` and `current`, rebuild. Use `wont_do` in place of `done` for dropped tickets |

Every command ends with a full rebuild, and its printed status (now, ready, blocked, warnings) is all you need to read afterwards. Act on any `WARNING` line it prints. The script handles mechanics only; deciding priorities, writing `why`, checking acceptance and keeping `lessons` stay your job.

If you have no way to run Python in this session, say so in one line and write BOARD.md by hand following the ordering rule at the top of the script. That's the only case where you write it yourself.

## meta.json

```json
{
  "project": "Project name",
  "next_id": 13,
  "current": "ISS-7",
  "closed_count": 6,
  "recent_closed": [
    {"id": "ISS-6", "title": "Set up DB", "status": "done", "resolution": "Postgres via Docker", "closed": "2026-11-13T13:40"}
  ],
  "lessons": ["Library X breaks with Node 22 - pinned to 20"]
}
```

- `current` is what the **user** said they are working on. It is a record of their choice, never yours.
- `recent_closed` keeps the latest 10, newest first. The `close` command maintains it.
- Keep only the latest 15 entries in `lessons`: short takeaways about what worked and what didn't. Drop or merge stale ones.

## Ticket file (open/ISS-N.json or closed/ISS-N.json)

```json
{
  "id": "ISS-7",
  "title": "Short imperative title",
  "description": "What it is, one line, for the board",
  "why": "Why it is worth doing, at whatever length that takes.",
  "type": "feature | bug | task | chore | spike",
  "priority": "P0 | P1 | P2 | P3",
  "status": "backlog | todo | in_progress | blocked | done | wont_do",
  "depends_on": ["ISS-6"],
  "acceptance": ["Concrete, checkable done-condition"],
  "labels": [],
  "blocked_reason": null,
  "resolution": null,
  "notes": [{"at": "2026-11-13T13:40", "text": "Tried X - failed because Y"}],
  "history": [{"at": "2026-11-13T13:40", "event": "todo -> in_progress"}],
  "created": "2026-11-13T13:35",
  "updated": "2026-11-13T13:40"
}
```

The id prefix is the project's own (`ISS-`, `SM-`, `ED-`…). Keep it consistent within a tracker.

Priorities say how much a ticket matters, not what happens next.
**P0** is broken or blocking everything else. **P1** is important.
**P2** is normal work. **P3** is worth not forgetting.

**`description` is for the board. `why` is the record, and it is the part that matters.**

A ticket read six weeks later is read for its `why`. What made this worth opening, what goes wrong without it, what is already known about it, what has been ruled out and for what reason. A line that only says what to do is worth almost nothing by then — the reasoning is the expensive part and the part nobody can reconstruct. There is no length limit and brevity is not a virtue here; several paragraphs is normal for anything that took thinking to arrive at. If all you have is what to do and not why, write that down plainly in `why` rather than padding it.

## Rules

**When the user gives new work:**
1. Split it into tickets, each roughly one sitting of work with clear acceptance criteria. Vague asks become a `spike` ticket to investigate first.
2. Set `depends_on` whenever one ticket truly needs another finished first. Only reference IDs that exist, and never create a cycle.
3. Assign priority based on urgency and on how much other work the ticket unblocks. New tickets start as `todo`, or `backlog` if the user said "someday" or "later".
4. Write the `why` out properly, as above. This is the step worth spending time on.
5. Check the open tickets for duplicates and overlap (start from `list`; open a file when a title looks close). Merge or link them instead of adding near-copies.
6. Write each ticket to `open/` as a complete file, bump `next_id` in meta.json, then run `build`.
7. Reply with a short summary: the tickets you created, and what is now open that was not before.

**What is being worked on:**
- **The user chooses.** When they say what they are working on, run `start ID`. Never set something `in_progress` because you concluded it was next.
- Only one ticket is `in_progress` at a time.
- When asked what is ready, give the `Ready:` line from the script's output. It is already in board order. That is an answer to a question, not a decision, and it ends there.
- A dependency is met when the ticket is closed as `done`. If the script warns that a dependency was closed as won't do, tell the user and ask whether to drop the dependency or rescope the ticket.
- A ticket with unmet dependencies stays `todo`. Use `blocked` only for outside blockers (waiting on the user, an API key, a decision), and fill in `blocked_reason`.

**While working:**
- Add a note to the ticket for anything worth remembering: approaches that failed and why, decisions made, gotchas. If a note matters beyond this ticket, also add a one-line takeaway to `lessons` in meta.json. Run `build` after editing either file.
- If the work turns up new problems, open new tickets (`bug` for breakage) instead of quietly growing the current one.

**Closing a ticket (done or wont_do):**
1. For `done`, check each acceptance item first. Add any final notes to the ticket file.
2. Run `close ID done "one-line resolution"` (or `wont_do`). It moves the file, updates meta.json and rebuilds.
3. Stop. What happens next is the user's call, not yours.

**Reopening:** if a closed ticket turns out to be broken, open a new `bug` ticket that references it. Don't move the old file back. Only read the old ticket's notes if they'll help.

**When the user asks for status ("where are we", "what's next"):** run `build` and answer from its output in 2-4 lines: what's current, what's ready to pick up, anything blocked, and done/total. Point to BOARD.md for the full picture.

## What the board shows

The script writes, in this order: a title and "Updated" line (counts, and the latest timestamp found in the tickets, so a rebuild with no change gives an identical file), **Now**, **Ready to pick up** (first 5), then tables for Blocked, To do, Backlog, Recently closed, and the Lessons list. Empty sections are left out. Older closed tickets aren't shown; they stay in `closed/` if anyone wants them.

The order inside every table is set by the rule at the top of the script: priority, then how many open tickets each one unblocks, then oldest id first. It describes what is open; it is not a running order. The order of work is the user's to choose.

## Housekeeping

- Read a ticket file before you change it, and always write complete, valid JSON.
- IDs only ever go up (`next_id`). Never reuse one.
- Don't narrate tracker upkeep to the user. Mention it only when tickets are created, completed, or when the plan changes.

## build_board.py

Write this to `.tracker/build_board.py` exactly as given, whenever the setup check above says to.

```python
#!/usr/bin/env python3
"""
build_board.py - board builder for the issue-tracker skill.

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
  builds with no ticket change produce identical files.

USAGE (TRACKER is the .tracker folder):
  python build_board.py TRACKER build
  python build_board.py TRACKER list
  python build_board.py TRACKER start ID
  python build_board.py TRACKER close ID done|wont_do "one-line resolution"
  Every command finishes by rebuilding BOARD.md and printing a short status.

Do not edit this copy. The source of truth is the issue-tracker skill.
"""
import json, os, re, sys
from datetime import datetime
from pathlib import Path

VERSION = "1"
PRI = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}
RECENT_MAX = 10
READY_SHOWN = 5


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
    closed = {}  # status of closed deps, read by the script, never by the model

    def dep_state(d):
        if d in tickets:
            return "open"
        if d not in closed:
            p = root / "closed" / f"{d}.json"
            closed[d] = load(p).get("status") if p.exists() else "missing"
        return closed[d]

    def key(t):
        return (PRI.get(t.get("priority"), 9), -unblocks[t["id"]], num(t["id"]), t["id"])

    order = sorted(tickets.values(), key=key)
    return meta, tickets, order, unblocks, dep_state


def waiting_on(t, dep_state):
    out = []
    for d in t.get("depends_on") or []:
        s = dep_state(d)
        if s == "done":
            continue
        label = "won't do" if s == "wont_do" else s
        out.append(d if s == "open" else f"{d} ({label})")
    return out


def render(root):
    meta, tickets, order, unblocks, dep_state = read_state(root)
    by = lambda st: [t for t in order if t.get("status") == st]
    todo, blocked, backlog, prog = by("todo"), by("blocked"), by("backlog"), by("in_progress")
    ready = [t for t in todo if not waiting_on(t, dep_state)]
    cur = tickets.get(meta.get("current")) or (prog[0] if prog else None)

    stamps = [t.get(k) for t in tickets.values() for k in ("updated", "created")]
    stamps += [r.get("closed") for r in meta.get("recent_closed") or []]
    stamps = [s for s in stamps if s]
    stamp = max(stamps).replace("T", " ")[:16] if stamps else "-"

    L = [f"# {meta.get('project', 'Project')} - Board",
         f"_Updated {stamp} · {meta.get('closed_count', 0)} closed · {len(tickets)} open_", ""]
    L.append(f"**▶ Now:** {cur['id']} - {cur['title']} ({cur.get('priority')})" if cur
             else "**▶ Now:** nothing in progress")
    if ready:
        shown = " · ".join(f"{t['id']} {t['title']}" for t in ready[:READY_SHOWN])
        more = f" · +{len(ready) - READY_SHOWN} more" if len(ready) > READY_SHOWN else ""
        L.append(f"**Ready to pick up:** {shown}{more}")
    L.append("")

    def table(title, head, rows):
        if not rows:
            return
        L.extend([f"## {title}", "| " + " | ".join(head) + " |",
                  "|" + "|".join("---" for _ in head) + "|"])
        L.extend("| " + " | ".join(cell(c) for c in r) + " |" for r in rows)
        L.append("")

    table("🚧 Blocked", ["ID", "P", "Title", "Why"],
          [[t["id"], t.get("priority"), t["title"], t.get("blocked_reason")] for t in blocked])
    table("📋 To do", ["ID", "P", "Title", "Waiting on"],
          [[t["id"], t.get("priority"), t["title"], ", ".join(waiting_on(t, dep_state)) or "-"] for t in todo])
    table("🗂 Backlog", ["ID", "P", "Title"],
          [[t["id"], t.get("priority"), t["title"]] for t in backlog])
    table("✅ Recently closed", ["ID", "Title", "Resolution"],
          [[r.get("id"), r.get("title"), r.get("resolution")] for r in (meta.get("recent_closed") or [])[:RECENT_MAX]])
    if meta.get("lessons"):
        L.append("## 🧠 Lessons learned")
        L.extend(f"- {cell(x)}" for x in meta["lessons"])
        L.append("")

    with open(root / "BOARD.md", "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L).rstrip("\n") + "\n")

    # short status for the model's context
    print(f"BOARD.md rebuilt: {len(tickets)} open, {meta.get('closed_count', 0)} closed")
    print("Now: " + (f"{cur['id']} {cur['title']} ({cur.get('priority')})" if cur else "nothing in progress"))
    print("Ready: " + (", ".join(t["id"] for t in ready) or "none"))
    if blocked:
        print("Blocked: " + ", ".join(f"{t['id']} ({t.get('blocked_reason') or 'no reason given'})" for t in blocked))
    warn = []
    if len(prog) > 1:
        warn.append("more than one ticket in_progress: " + ", ".join(t["id"] for t in prog))
    if meta.get("current") and meta["current"] not in tickets:
        warn.append(f"meta.current {meta['current']} is not an open ticket")
    for t in order:
        if t.get("status") in ("done", "wont_do"):
            warn.append(f"{t['id']} is {t['status']} but still in open/ (use close)")
        for d in t.get("depends_on") or []:
            s = dep_state(d)
            if s in ("missing", "wont_do"):
                warn.append(f"{t['id']} depends on {d}, which is {'closed as won' + chr(39) + 't do' if s == 'wont_do' else s}")
    for w in warn:
        print("WARNING: " + w)
    return order, unblocks, dep_state


def history(t, event):
    t["updated"] = now()
    t.setdefault("history", []).append({"at": t["updated"], "event": event})


def main(argv):
    if len(argv) < 3:
        sys.exit(__doc__)
    root, cmd, args = Path(argv[1]), argv[2], argv[3:]
    if cmd == "build":
        render(root)
    elif cmd == "list":
        order, unblocks, dep_state = render(root)
        print("--- open tickets, board order ---")
        for t in order:
            w = waiting_on(t, dep_state)
            extra = (f"  waits:{','.join(w)}" if w else "") + (f"  unblocks:{unblocks[t['id']]}" if unblocks[t["id"]] else "")
            print(f"{t['id']}  {t.get('priority')}  {t.get('status')}  {t['title']}{extra}")
    elif cmd == "start" and len(args) == 1:
        tid = args[0]
        p = root / "open" / f"{tid}.json"
        if not p.exists():
            sys.exit(f"{tid} is not an open ticket")
        for q in (root / "open").glob("*.json"):
            o = load(q)
            if o["id"] != tid and o.get("status") == "in_progress":
                o["status"] = "todo"
                history(o, "in_progress -> todo (user switched to " + tid + ")")
                save(q, o)
                print(f"{o['id']} moved back to todo")
        t = load(p)
        history(t, f"{t.get('status')} -> in_progress")
        t["status"] = "in_progress"
        save(p, t)
        meta = load(root / "meta.json")
        meta["current"] = tid
        save(root / "meta.json", meta)
        render(root)
    elif cmd == "close" and len(args) == 3 and args[1] in ("done", "wont_do"):
        tid, status, resolution = args
        src = root / "open" / f"{tid}.json"
        if not src.exists():
            sys.exit(f"{tid} is not an open ticket")
        t = load(src)
        history(t, f"{t.get('status')} -> {status}")
        t["status"], t["resolution"] = status, resolution
        (root / "closed").mkdir(exist_ok=True)
        save(root / "closed" / f"{tid}.json", t)
        src.unlink()
        meta = load(root / "meta.json")
        meta["closed_count"] = meta.get("closed_count", 0) + 1
        rc = [r for r in meta.get("recent_closed") or [] if r.get("id") != tid]
        rc.insert(0, {"id": tid, "title": t["title"], "status": status,
                      "resolution": resolution, "closed": t["updated"]})
        meta["recent_closed"] = rc[:RECENT_MAX]
        if meta.get("current") == tid:
            meta["current"] = None
        save(root / "meta.json", meta)
        render(root)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    main(sys.argv)
```