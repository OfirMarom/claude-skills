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
  BOARD.md         # the view for humans; rebuilt after every change
  open/            # one file per OPEN ticket: ISS-7.json
  closed/          # one file per CLOSED ticket (done or wont_do)
```

**Context rule:** in normal work, read only `meta.json` and the files in `open/`. Never read `closed/` unless the user asks about past work, or you truly need a closed ticket's notes (for example, a bug came back). To check whether a dependency is finished, see whether `closed/ISS-N.json` exists by listing the folder. Don't open it.

If there's no project folder (a plain chat with no persistent files), tell the user in one line that the tracker needs a folder to persist in, and ask where to keep it.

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
- Keep only the latest 10 entries in `recent_closed`, newest first. Drop the oldest when you add one.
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
5. Check the open tickets for duplicates and overlap. Merge or link them instead of adding near-copies.
6. Write each ticket to `open/`, bump `next_id`, and rebuild the board.
7. Reply with a short summary: the tickets you created, and what is now open that was not before.

**What is being worked on:**
- **The user chooses.** When they say what they are working on, set it `in_progress` and point `current` at it. Never set something `in_progress` because you concluded it was next.
- Only one ticket is `in_progress` at a time.
- When asked what is ready, you may list the `todo` tickets whose dependencies are met, highest priority first, then by how many open tickets each unblocks, then oldest first. That is an answer to a question, not a decision, and it ends there.
- A dependency is met when its file is in `closed/` with status `done`. If a dependency was closed as `wont_do`, say so and ask whether to drop the dependency or rescope the ticket.
- A ticket with unmet dependencies stays `todo`. Use `blocked` only for outside blockers (waiting on the user, an API key, a decision), and fill in `blocked_reason`.

**While working:**
- Add a note to the ticket for anything worth remembering: approaches that failed and why, decisions made, gotchas. If a note matters beyond this ticket, also add a one-line takeaway to `lessons` in meta.json.
- If the work turns up new problems, open new tickets (`bug` for breakage) instead of quietly growing the current one.

**Closing a ticket (done or wont_do):**
1. For `done`, check each acceptance item. Set `status`, a one-line `resolution`, `updated`, and a `history` entry.
2. **Move the file** from `open/ISS-N.json` to `closed/ISS-N.json`, then delete the original from `open/`.
3. In meta.json: increase `closed_count`, add the ticket to the top of `recent_closed` (trimmed to 10), and set `current` to null.
4. Rebuild the board, and stop. What happens next is the user's call, not yours.

**Reopening:** if a closed ticket turns out to be broken, open a new `bug` ticket that references it. Don't move the old file back. Only read the old ticket's notes if they'll help.

**When the user asks for status ("where are we", "what's next"):** read meta.json and the files in `open/`, then answer in 2-4 lines: what's current, what's ready to pick up, anything blocked, and done/total. Point to BOARD.md for the full picture.

## BOARD.md format

Build it only from meta.json plus `open/`. Never read `closed/` to make it.

```markdown
# <Project> - Board
_Updated 2026-11-13 13:40 · 6 closed · 7 open_

**▶ Now:** ISS-7 - Add login form (P1)
**Ready to pick up:** ISS-8 Session handling · ISS-11 Error toasts

## 🚧 Blocked
| ID | P | Title | Why |

## 📋 To do
| ID | P | Title | Waiting on |

## 🗂 Backlog
| ID | P | Title |

## ✅ Recently closed
| ID | Title | Resolution |

## 🧠 Lessons learned
- (from meta.lessons)
```

The to-do table is sorted by priority so the board reads at a glance. It is a list of what is open, not a running order — the order is the user's to choose. Leave out empty sections. Older closed tickets aren't shown; they stay in `closed/` if anyone wants them.

## Housekeeping

- Read a file before you change it, and always write complete, valid JSON.
- IDs only ever go up (`next_id`). Never reuse one.
- When you have a shell, read every open ticket in one call (e.g. `cat .tracker/open/*.json`) instead of one file at a time.
- Don't narrate tracker upkeep to the user. Mention it only when tickets are created, completed, or when the plan changes.