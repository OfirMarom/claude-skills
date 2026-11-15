# Issue Tracker

A [Claude skill](https://support.anthropic.com/en/articles/12111783-what-are-skills) that keeps a lightweight, self-managed issue tracker for your project, so Claude maintains the record and you stay in charge of what gets worked on.

## The Idea

You hand Claude work, bugs and progress updates. Claude turns them into tickets, sets priorities and dependencies, and keeps a human-readable board up to date. **Claude never decides what to work on. You do.** The tracker exists so you can see what is open, why each thing matters and where it stands, not so Claude can pick the next job and start it.

## What This Skill Does

- splits new work into tickets, each roughly one sitting, with checkable acceptance criteria (vague asks become a `spike` to investigate first)
- records **why** each ticket is worth doing, not just what to do, so it still makes sense weeks later
- sets priorities (`P0`–`P3`) and `depends_on` links, and checks for duplicates before adding anything
- tracks what you say you are working on, with only one ticket `in_progress` at a time
- answers "what's ready?" and "where are we?" in a few lines
- closes tickets as `done` or `wont_do` with a one-line resolution
- builds the board with a script, so `BOARD.md` always matches the tickets exactly and never drifts
- keeps short notes and lessons learned from what worked and what didn't

## How It Stores Things

Everything lives in `.tracker/` in your project root, created on first use:

```
.tracker/
  meta.json        # counters, current ticket, recent closures, lessons
  BOARD.md         # the view for humans, built by build_board.py, never by hand
  build_board.py   # the board builder
  open/            # one JSON file per open ticket
  closed/          # one JSON file per closed ticket
```

Claude reads `meta.json` and a one-line-per-ticket summary from the script, and opens a ticket file only when it needs the full contents, so the context stays small however many tickets you have closed. Open `BOARD.md` any time for the full picture.

The skill needs a project folder to persist in, so it works best in Claude Code or any session with file access.

## The Board Script

`BOARD.md` is rebuilt in full from the ticket files by `build_board.py`, never patched by hand. The same input always gives the same board.

The script's source is embedded at the bottom of [`SKILL.md`](SKILL.md), so the skill still installs as a single file. The first time the skill runs in a project, Claude writes the script to `.tracker/build_board.py`, and rewrites it whenever its version differs from the one in the skill. Don't edit the generated copy; change the script in `SKILL.md` instead.

| Command | What it does |
|---|---|
| `build` | Rebuilds `BOARD.md` and prints a short status |
| `list` | Rebuilds, then prints one line per open ticket in board order |
| `start ID` | Marks a ticket `in_progress` when you say you're working on it |
| `close ID done "resolution"` | Closes a ticket and moves it to `closed/` (use `wont_do` for dropped ones) |

The script does the mechanical work (ordering, moving files, updating counts, checking dependencies, warning about inconsistencies). Priorities, the `why` of each ticket, acceptance checks and lessons stay Claude's job.

**Requirement:** Python 3 (`python` or `python3`). Without it, Claude says so and writes `BOARD.md` by hand following the ordering rule in the script.

## Installation

See the [main README](../README.md#installation) for install instructions. The skill file is [`SKILL.md`](SKILL.md). This skill is standalone and does not depend on any other skill, apart from needing Python to run the board script.

## Example Prompts

- "Add these to the tracker: login form, session handling, error toasts."
- "Found a bug: the export crashes on empty rows."
- "I'm working on ISS-7 now."
- "ISS-7 is done."
- "What's ready to pick up?"
- "Where do we stand?"
