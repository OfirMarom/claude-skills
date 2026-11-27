# Issue Tracker

A [Claude Code plugin](https://code.claude.com/docs/en/plugins) that keeps a lightweight, self-managed issue tracker for your project, so Claude maintains the record and you stay in charge of what gets worked on.

## The Idea

You hand Claude work, bugs and progress updates. Claude turns them into tickets, sets priorities and dependencies, and keeps a human-readable board up to date. **Claude never decides what to work on. You do.** The tracker exists so you can see what is open, why each thing matters and where it stands, not so Claude can pick the next job and start it.

## What It Does

- splits new work into tickets, each roughly one sitting, with checkable acceptance criteria (vague asks become a `spike` to investigate first)
- records **why** each ticket is worth doing, not just what to do, so it still makes sense weeks later
- sets priorities (`P0`–`P3`) and `depends_on` links, and checks for duplicates before adding anything
- opens a ticket before any change worth its own commit, and closes it after, with the acceptance checked
- tracks what you say you are working on, with only one ticket `in_progress` at a time
- answers "what's ready?", "where are we?" and "when did we fix that, and why?" in a few lines
- keeps short notes and lessons learned from what worked and what didn't

## What's in the Plugin

```
issue-tracker/
  SKILL.md               # the instructions Claude follows
  scripts/tracker.py     # the ticket tool: board, search, edits
  scripts/hook.py        # the two hooks below
  scripts/py.sh          # finds a working Python: the project's .venv, then uv, then PATH
  hooks/hooks.json       # wires the hooks into Claude Code
```

**The ticket tool.** Every mechanical change goes through `tracker.py`, so Claude works from a few lines of output instead of reading ticket files into its context:

| Command | What it does |
|---|---|
| `init` / `build` / `list [--label L]` | Start a tracker; rebuild `BOARD.md` and print the status; one line per open ticket |
| `show ID` / `search WORDS...` | Read one ticket, open or closed, with its checks and the commits that name it; search all tickets |
| `new ...` | Create a ticket in one command, its `why` read from stdin and every time stamped by the tool |
| `why ID --append\|--replace` / `note ID` | Grow or rewrite a `why`, or add a note, with the text on stdin (no shell-escaping trouble) |
| `check ID N "how"` | Tick an acceptance item and record how it was verified; `close ... done` refuses while any is unticked |
| `start ID` / `close ID done\|wont_do "resolution"` | Record what you're working on; close a ticket |
| `set`, `add`, `remove` | Change fields, labels, dependencies, acceptance; `set ID blocked_on user` puts a ticket under "Waiting on you" |
| `group LABEL` | Give a label its own table on the board |
| `lesson` / `lesson-rm` | Keep the lessons list |

Claude never hand-writes ticket files, so their shape and timestamps are always right. The board is always rebuilt in full from the ticket files, never patched, so it can't drift. Its order is fixed and written at the top of the script: priority, then how many open tickets each one unblocks, then oldest first. Writing a ticket's `why` stays a careful job for Claude: the tool takes care of the mechanics, not the reasoning.

**The hooks.** Instructions are requests; hooks always run.
- *Session start*: in a repo with `.tracker/`, the board is rebuilt and Claude gets a short briefing and the current status, so every session starts knowing where the project stands.
- *Before `git commit`*: a commit whose message names no existing ticket is blocked, and Claude is told to open or find one. `[no-ticket]` in the message lets a commit through on purpose.

Outside a repo with a `.tracker/` folder, both hooks do nothing. The commit check reads the tracker of the repo the commit runs in, following `cd` and `git -C`, so committing to a neighbouring repo checks that repo's tickets.

Tests for the commit check: `python tests/test_hook.py` (standard library only).

## How It Stores Things

```
.tracker/
  meta.json        # project, id prefix, counters, current ticket, recent closures, lessons
  BOARD.md         # the view for humans, built by the tool, never by hand
  open/            # one JSON file per open ticket
  closed/          # one JSON file per closed ticket
```

Closed tickets are kept but not read by default; `search` finds them when they matter. Open `BOARD.md` any time for the full picture.

**Requirement:** Python 3.8+, found in the project's `.venv`, through `uv`, or as `python3`/`python`/`py` on PATH (Windows Store stubs are skipped). If none works, Claude says so and waits rather than editing the tracker by hand.

## Installation

In Claude Code:

```
/plugin marketplace add OfirMarom/claude-skills
/plugin install issue-tracker@ofir-skills
```

Choose **project** scope to turn it on for everyone who works in that repository. See the [main README](../README.md#installation) for more.

This is a plugin rather than a single-file skill because it ships a script and hooks, so it isn't available as a claude.ai upload.

**Upgrading from the single-file skill:** turn off the old `issue-tracker` skill in your claude.ai settings and remove any `~/.claude/skills/issue-tracker` copy, so Claude doesn't see two. In each project, delete `.tracker/build_board.py`, and trim the tracker section of `CLAUDE.md` to what is specific to that repo (its ticket prefix, labels and what they mean, which tracker a kind of fault belongs in); the plugin covers the general rules. Existing `.tracker/` folders work as they are.

## Example Prompts

- "Add these to the tracker: login form, session handling, error toasts."
- "Found a bug: the export crashes on empty rows."
- "I'm working on the login form now."
- "The login form is done."
- "What's ready to pick up?"
- "When did we fix the audio drift, and why?"
