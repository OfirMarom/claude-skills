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
- keeps short notes and lessons learned from what worked and what didn't

## How It Stores Things

Everything lives in `.tracker/` in your project root, created on first use:

```
.tracker/
  meta.json     # counters, current ticket, recent closures, lessons
  BOARD.md      # the view for humans, rebuilt after every change
  open/         # one JSON file per open ticket
  closed/       # one JSON file per closed ticket
```

Claude reads only `meta.json` and `open/` during normal work, so the context stays small however many tickets you have closed. Open `BOARD.md` any time for the full picture.

The skill needs a project folder to persist in, so it works best in Claude Code or any session with file access.

## Installation

See the [main README](../README.md#installation) for install instructions. The skill file is [`SKILL.md`](SKILL.md). This skill is standalone and does not depend on any other skill.

## Example Prompts

- "Add these to the tracker: login form, session handling, error toasts."
- "Found a bug: the export crashes on empty rows."
- "I'm working on ISS-7 now."
- "ISS-7 is done."
- "What's ready to pick up?"
- "Where do we stand?"
