#!/usr/bin/env python3
"""
hook.py - the issue-tracker plugin's Claude Code hooks.

  session-start  In a repo with .tracker/, rebuild the board and print a short
                 briefing. SessionStart stdout becomes context for Claude.
  pre-commit     Before a `git commit` runs through the Bash tool, check that the
                 message names an existing ticket. Exit code 2 blocks the commit
                 and shows stderr to Claude. "[no-ticket]" in the message lets a
                 commit through on purpose.

Both do nothing outside a repo with a .tracker/ folder, and both fail open:
an unexpected error never blocks work.
"""
import io, json, os, re, sys
from contextlib import redirect_stdout
from pathlib import Path

sys.dont_write_bytecode = True  # keep the installed plugin folder clean
sys.path.insert(0, str(Path(__file__).resolve().parent))

BRIEFING = """[issue-tracker] This repo keeps its record in .tracker/ through the issue-tracker skill.
- The status below is current; the full board is .tracker/BOARD.md.
- Every change worth its own commit gets a ticket first, with its why written out: opened before the work, closed after it. Commit messages name their ticket; a hook blocks ones that don't.
- Make every tracker change through the issue-tracker skill, never by editing .tracker/ by hand.
- The user decides what gets worked on. The board is a record, not a queue."""

BLOCKED = """Blocked by issue-tracker: this repo tracks every commit-worthy change, and this commit message names no existing ticket.
Find or open the ticket for this work with the issue-tracker skill and put its id in the message, for example "{example}: what changed and why".
If this commit genuinely needs no ticket, add [no-ticket] to the message and tell the user why."""


def find_tracker(start):
    p = Path(start or ".").resolve()
    for d in [p, *p.parents]:
        if (d / ".tracker" / "meta.json").is_file():
            return d / ".tracker"
    return None


def read_input():
    try:
        return json.load(sys.stdin)
    except Exception:
        return {}


def session_start(data):
    root = find_tracker(os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd"))
    if not root:
        return 0
    import tracker
    buf = io.StringIO()
    try:
        with redirect_stdout(buf):
            tracker.render(root, brief=True)
        status = buf.getvalue().strip()
    except Exception as e:  # a broken ticket file must not break the session
        status = f"Board could not be rebuilt: {e}"
    print(BRIEFING)
    print(status)
    if (root / "build_board.py").exists():
        print("Note: .tracker/build_board.py is an old copy from before the plugin; the plugin runs its own. Tell the user it can be deleted.")
    return 0


GIT_COMMIT = re.compile(r"\bgit((?:\s+(?:-C|-c)\s+(?:\"[^\"]*\"|'[^']*'|\S+)|\s+--?[\w-]+(?:=\S+)?)*)\s+commit\b")
CD = re.compile(r"(?:^|[;&|(]|\bthen|\bdo)\s*(?:cd|pushd)\b(?:\s+(\"[^\"]*\"|'[^']*'|[^\s;&|)]+))?")
DASH_C = re.compile(r"-C\s+(\"[^\"]*\"|'[^']*'|\S+)")


def to_native(path, nt=None):
    """Git Bash spells C:\\x as /c/x; turn that back into a path Python can open."""
    nt = os.name == "nt" if nt is None else nt
    path = path.strip("\"'")
    m = re.match(r"^/([a-zA-Z])(/.*)?$", path)
    if nt and m:
        return f"{m.group(1).upper()}:{m.group(2) or '/'}"
    return os.path.expanduser(path)


def commit_dir(cmd, cwd, nt=None):
    """The directory `git commit` runs in: cwd, then each cd/pushd before the
    commit in order, then any `git -C X`. Falls back to cwd when there's neither."""
    m = GIT_COMMIT.search(cmd)
    if not m:
        return Path(cwd or ".")
    d = Path(to_native(cwd or ".", nt))
    for c in CD.finditer(cmd[:m.start()]):
        target = c.group(1)
        if target in (None, "~"):
            d = Path(os.path.expanduser("~"))
        elif target != "-":
            d = d / to_native(target, nt)
    for c in DASH_C.finditer(m.group(1) or ""):
        d = d / to_native(c.group(1), nt)
    return d


def commit_message(cmd, cwd):
    """The text to search for a ticket id: the inline message, or the -F file."""
    m = re.search(r"(?:-F|--file)[ =](\"[^\"]+\"|'[^']+'|\S+)", cmd)
    if m and m.group(1).strip("\"'") == "-":
        return cmd  # message comes on stdin, e.g. a heredoc: it's in the command itself
    if m:
        try:
            return (Path(cwd or ".") / m.group(1).strip("\"'")).read_text(encoding="utf-8", errors="replace")
        except Exception:
            return None
    return cmd


def pre_commit(data):
    cmd = (data.get("tool_input") or {}).get("command") or ""
    if not re.search(r"\bgit\b[^;&|]*\bcommit\b", cmd):
        return 0
    cwd = str(commit_dir(cmd, data.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR")))
    root = find_tracker(cwd)  # the tracker of the repo the commit lands in
    if not root:
        return 0
    if "--no-edit" in cmd or not re.search(r"(?:\s-[a-zA-Z]*m|--message|\s-F|--file)\b", cmd):
        return 0  # amending without a new message, or no message we can see
    text = commit_message(cmd, cwd)
    if text is None or "[no-ticket]" in text:
        return 0
    ids = set(re.findall(r"\b[A-Za-z][A-Za-z0-9]*-\d+\b", text))
    if any((root / f / f"{i}.json").exists() for i in ids for f in ("open", "closed")):
        return 0
    example = "ISS-12"
    tickets = sorted((root / "open").glob("*.json")) + sorted((root / "closed").glob("*.json"))
    if tickets:
        example = re.sub(r"\d+$", "12", tickets[0].stem)
    print(BLOCKED.format(example=example), file=sys.stderr)
    return 2


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    data = read_input()
    try:
        code = {"session-start": session_start, "pre-commit": pre_commit}[mode](data)
    except Exception:
        code = 0
    sys.exit(code)


if __name__ == "__main__":
    main()
