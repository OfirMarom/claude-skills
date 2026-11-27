"""
Tests for the commit check in scripts/hook.py. Standard library only.

  python issue-tracker/tests/test_hook.py        (any Python 3.8+)

Each test runs the real hook as Claude Code would: JSON on stdin, exit code 0
to allow, 2 to block. Two repos side by side, each with its own tracker:
shortmax (SM-1) and opencut (ED-1). The session always starts in shortmax.
"""
import json, subprocess, sys, tempfile, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOOK = HERE.parent / "scripts" / "hook.py"
sys.path.insert(0, str(HOOK.parent))
import hook  # noqa: E402


def make_tracker(repo, tid):
    t = repo / ".tracker"
    (t / "open").mkdir(parents=True)
    (t / "closed").mkdir()
    (t / "meta.json").write_text(json.dumps({"project": repo.name, "next_id": 2, "closed_count": 0,
                                             "recent_closed": [], "lessons": [], "current": None}))
    (t / "open" / f"{tid}.json").write_text(json.dumps({"id": tid, "title": "t", "priority": "P2",
                                                        "status": "todo", "why": "w"}))


class CommitCheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        base = Path(cls.tmp.name)
        cls.shortmax, cls.opencut, cls.plain = base / "shortmax", base / "opencut", base / "plain"
        make_tracker(cls.shortmax, "SM-1")
        make_tracker(cls.opencut, "ED-1")
        cls.plain.mkdir()
        (cls.opencut / "msg.txt").write_text("ED-1: from a file\n")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def run_hook(self, command, cwd=None):
        data = {"cwd": str(cwd or self.shortmax), "tool_name": "Bash", "tool_input": {"command": command}}
        r = subprocess.run([sys.executable, str(HOOK), "pre-commit"], input=json.dumps(data),
                           capture_output=True, text=True)
        return r.returncode

    def allows(self, command, **kw):
        self.assertEqual(self.run_hook(command, **kw), 0, command)

    def blocks(self, command, **kw):
        self.assertEqual(self.run_hook(command, **kw), 2, command)

    # --- the bug: the commit runs in another repo
    def test_cd_into_other_repo(self):
        self.allows('cd ../opencut && git commit -m "ED-1: x"')

    def test_git_dash_C_other_repo(self):
        self.allows('git -C ../opencut commit -m "ED-1: x"')

    def test_other_repo_checks_its_own_tracker(self):
        self.blocks('cd ../opencut && git commit -m "SM-1: x"')   # SM-1 is shortmax's, not opencut's
        self.blocks('git -C ../opencut commit -m "SM-1: x"')
        self.blocks('cd ../opencut && git add -A && git commit -m "no ticket"')

    # --- plain commits behave exactly as before
    def test_plain_commit_unchanged(self):
        self.allows('git commit -m "SM-1: x"')
        self.blocks('git commit -m "ED-1: x"')
        self.blocks('git commit -m "no ticket"')
        self.allows('git commit -m "bump [no-ticket]"')
        self.allows("git commit --amend --no-edit")
        self.allows("git log --oneline")

    # --- the details of finding the directory
    def test_chained_and_quoted_cd(self):
        self.allows('cd .. && cd "opencut" && git commit -m "ED-1: x"')
        self.allows('pushd ../opencut && git commit -m "ED-1: x" && popd')

    def test_cd_after_the_commit_does_not_count(self):
        self.allows('git commit -m "SM-1: x" && cd ../opencut')

    def test_absolute_cd(self):
        self.allows(f'cd "{self.opencut}" && git commit -m "ED-1: x"')

    def test_heredoc_message_in_other_repo(self):
        self.allows("cd ../opencut; git commit -F - <<'EOF'\nED-1: multi-line\n\nbody\nEOF")
        self.blocks("cd ../opencut; git commit -F - <<'EOF'\nno ticket\nEOF")

    def test_message_file_read_from_the_commit_dir(self):
        self.allows("cd ../opencut && git commit -F msg.txt")

    def test_repo_without_tracker_is_left_alone(self):
        self.allows('cd ../plain && git commit -m "anything"')

    def test_git_bash_drive_paths(self):
        self.assertEqual(hook.to_native("/c/Users/ofire/x", nt=True), "C:/Users/ofire/x")
        self.assertEqual(hook.to_native("/c", nt=True), "C:/")
        self.assertEqual(hook.to_native("../opencut", nt=True), "../opencut")
        self.assertEqual(hook.to_native("/c/Users", nt=False), "/c/Users")


if __name__ == "__main__":
    unittest.main(verbosity=2)
