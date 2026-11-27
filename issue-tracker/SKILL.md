---
name: issue-tracker
description: Project issue tracker kept in .tracker/. Use before any code change or commit in a repo that has a .tracker/ folder (every commit-worthy change needs a ticket), and whenever the user gives project tasks, reports progress or bugs, asks what's next or where things stand, or asks when or why something was done.
---

# Issue Tracker

You keep the project's record. The user hands you work; you turn it into tickets, set priorities and dependencies, and keep the record current.

**You never decide what to work on. The user does.** The tracker exists so they can see what is open, what each thing is for, and where it stands — not so you can pick the next job and start it. Answering "what's ready?" is useful. Starting something because it came up next is not.

The user reads the board to see where things stand. They can edit the tracker, but they should never have to.

## Layout

Everything lives in the project root under `.tracker/`:

```
.tracker/
  meta.json        # small index: project, prefix, counters, current ticket, recent closures, lessons
  BOARD.md         # the view for humans; built by the tracker tool, never by hand
  open/            # one file per OPEN ticket: SM-7.json
  closed/          # one file per CLOSED ticket (done or wont_do)
```

To start a tracker in a new repo, create `.tracker/meta.json` with `project`, `prefix` (such as `"ISS-"`), `"next_id": 1`, `"closed_count": 0`, `"current": null`, `"recent_closed": []`, `"lessons": []`, then run `build`.

## The tracker tool

Every mechanical change goes through one script that ships with this plugin. Run it from the project root, always through `py.sh`, which finds a working Python (the project's `.venv` first, then `uv`, then PATH):

```
bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" .tracker <command> ...
```

Don't call `python3` or `python` directly: on some machines those are stubs that don't run anything.

| Command | Use it to |
|---|---|
| `build` | Rebuild BOARD.md and print the status (now, ready, blocked, warnings) |
| `list` | See every open ticket as one line: id, priority, status, title, labels, waits, unblocks |
| `show ID` | Read one ticket, open or closed, including its why and notes |
| `search WORDS...` | Find tickets, open and closed, that contain all the words; one line each plus where it matched |
| `newid [N]` | Reserve the next N ids before writing new ticket files |
| `start ID` | Record that the user is working on ID |
| `close ID done\|wont_do "resolution"` | Close a ticket: moves it to `closed/`, updates meta.json |
| `set ID FIELD VALUE [...]` | Change title, description, priority, type, status (backlog/todo/blocked) or blocked_reason |
| `add ID FIELD VALUE` / `remove ID FIELD VALUE` | Change labels, depends_on or acceptance (remove acceptance by number or text) |
| `note ID "text"` | Add a dated note, to an open or a closed ticket |
| `lesson "text"` / `lesson-rm N` | Add or drop an entry in meta.json's lessons |

**Context rule: work from the tool's output, not the files.** Don't read ticket files, `meta.json` or `BOARD.md` to find something out; `list`, `show`, `search` and the status lines answer it in a fraction of the context. Open a ticket file only to write or rework its `why`, which the tool deliberately won't set from the command line. Use `search` before reading anything in `closed/`.

Every command that changes something rebuilds the board in full. **Never write or patch BOARD.md yourself, and never write your own builder.** Read the `WARNING` lines the tool prints and act on them. The tool checks the mechanics (valid priorities, existing dependencies, no cycles); priorities, the `why`, acceptance checks and lessons are your judgment.

**If the tool can't run** (`py.sh` reports no Python, or this skill's files are missing), say so and wait. Don't improvise a replacement and don't edit `.tracker/` by hand: a ticket written in the wrong shape still reads as a ticket, so nobody finds out until the reasoning they needed is a sentence long.

## Tickets

A ticket file (`open/SM-7.json`):

```json
{
  "id": "SM-7",
  "title": "Short imperative title",
  "description": "What it is, one line, for the board",
  "why": "Why it is worth doing, at whatever length that takes.",
  "type": "feature | bug | task | chore | spike",
  "priority": "P0 | P1 | P2 | P3",
  "status": "backlog | todo | in_progress | blocked | done | wont_do",
  "depends_on": ["SM-6"],
  "acceptance": ["Concrete, checkable done-condition"],
  "labels": [],
  "blocked_reason": null,
  "resolution": null,
  "notes": [],
  "history": [],
  "created": "2026-11-13T13:35",
  "updated": "2026-11-13T13:35"
}
```

Priorities say how much a ticket matters, not what happens next.
**P0** is broken or blocking everything else. **P1** is important.
**P2** is normal work. **P3** is worth not forgetting.

**`description` is for the board. `why` is the record, and it is the part that matters.**

A ticket read six weeks later is read for its `why`. What made this worth opening, what goes wrong without it, what is already known about it, what has been ruled out and for what reason. A line that only says what to do is worth almost nothing by then — the reasoning is the expensive part and the part nobody can reconstruct. There is no length limit and brevity is not a virtue here; several paragraphs is normal for anything that took thinking to arrive at. If all you have is what to do and not why, write that down plainly in `why` rather than padding it.

## Tickets and commits

**Anything worth its own commit gets a ticket, opened before the work and closed after it.** Not only work being put off: work starting right now too. A `why` written before the code is a specification the user can disagree with; written afterwards it is a justification, and by then the thing is built.

- **The line:** one ticket per thing that changes behaviour or shape — a column, a rule, a control, a fix. Not for adjustments inside work already under way (moving a date, fixing an indent), and not for questions. The test is whether it would deserve its own commit with its own `why`. Several commits serving one idea are still one ticket.
- **When the user asks for the work now,** that is their choice of what to work on: open the ticket, `start` it, do the work, then close it with the acceptance actually checked.
- **Noticed something mid-task that isn't this task?** Open a ticket for it and leave it unstarted.
- **Commit when a ticket's work is done; never push unasked.** The message names the ticket and says what changed and why, so it can be found and rolled back later. A hook blocks commits that name no existing ticket; `[no-ticket]` in the message gets past it, for the rare commit that truly needs none, and you tell the user why.
- **Talking to the user, name a ticket by its title, then its id in brackets:** "the stuck page after Done (SM-209)", never "SM-209" alone.

## Rules

**When the user gives new work:**
1. Split it into tickets, each roughly one sitting of work with clear acceptance criteria. Vague asks become a `spike` ticket to investigate first.
2. Check for duplicates and overlap with `list` and `search`. Merge or link instead of adding near-copies.
3. Reserve ids with `newid`, then write each ticket to `open/` as a complete file with its `why` written out properly. This is the step worth spending time on.
4. Set `depends_on` only where one ticket truly needs another finished first. Assign priority by urgency and by how much other work the ticket unblocks. New tickets start as `todo`, or `backlog` if the user said "someday" or "later".
5. Run `build`, then reply with a short summary: the tickets you created, and what is now open that wasn't before.

**What is being worked on:**
- **The user chooses.** When they say what they're working on, run `start ID`. Never start something because you concluded it was next.
- Only one ticket is `in_progress` at a time; `start` puts any other back to `todo`.
- When asked what is ready, give the `Ready:` line from the status. It is already in board order. That's an answer to a question, not a decision.
- If the tool warns that a dependency was closed as won't do, tell the user and ask whether to drop the dependency or rescope the ticket.
- Unmet dependencies keep a ticket `todo`. Use `blocked` only for outside blockers (waiting on the user, an API key, a decision), with a `blocked_reason`.

**While working:**
- `note` anything worth remembering: approaches that failed and why, decisions made, gotchas. If it matters beyond this ticket, also add a one-line `lesson`. Keep 15 lessons at most; when the tool lists them, merge or drop stale ones.
- New problems found along the way become new tickets (`bug` for breakage) instead of quietly growing the current one.

**Closing:** for `done`, check each acceptance item first and add any final notes. Then `close ID done "one-line resolution"` (or `wont_do`), commit, and stop. What happens next is the user's call.

**Reopening:** if a closed ticket turns out to be broken, open a new `bug` ticket that references it. Find the old one with `search` and read it with `show` only if its notes will help.

**Status ("where are we", "what's next"):** run `build` and answer from its output in 2-4 lines: what's current, what's ready, anything blocked, and done/total. Point to BOARD.md for the full picture.

## Housekeeping

- IDs only ever go up. Get them from `newid`; never reuse one.
- When you write or rework a ticket file (new tickets, a `why`), read it first if it exists, write complete, valid JSON, then run `build`.
- An old `.tracker/build_board.py` from before this plugin is obsolete; tell the user it can be deleted.
- Don't narrate tracker upkeep. Mention it only when tickets are created or closed, or when the plan changes.
