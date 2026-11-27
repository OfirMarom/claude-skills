#!/usr/bin/env bash
# Runs a Python script with the first working Python 3.8+ it finds:
#   1. the project's virtualenv (.venv/Scripts/python.exe on Windows, .venv/bin/python elsewhere)
#   2. the interpreter uv knows about (`uv python find`; creates nothing)
#   3. python3, python, py on PATH (Windows Store stubs fail the probe and are skipped)
# Hooks (hook.py) must never break a session: with no Python they exit 0, and only
# session start says so. Anything else (tracker.py) gets an error and exit 1.

proj="${CLAUDE_PROJECT_DIR:-$PWD}"
command -v cygpath >/dev/null 2>&1 && proj="$(cygpath -u "$proj")"

ok() { [ -n "$1" ] && "$1" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)' >/dev/null 2>&1; }

candidates=("$proj/.venv/Scripts/python.exe" "$proj/.venv/bin/python")
uv_bin="$(command -v uv 2>/dev/null || { [ -x "$HOME/.local/bin/uv" ] && echo "$HOME/.local/bin/uv"; })"
[ -n "$uv_bin" ] && candidates+=("$("$uv_bin" python find 2>/dev/null)")
candidates+=(python3 python py)

for c in "${candidates[@]}"; do
  if ok "$c"; then
    exec "$c" "$@"
  fi
done

if [ "$(basename "$1")" = "hook.py" ]; then
  if [ "$2" = "session-start" ] && [ -d "$proj/.tracker" ]; then
    echo "[issue-tracker] No Python 3 found (looked in .venv, uv, and PATH), so the tracker tool and the commit check can't run. Tell the user; don't edit .tracker/ by hand."
  fi
  exit 0
fi
echo "ERROR: no Python 3.8+ found (looked in $proj/.venv, uv, and python3/python/py on PATH)." >&2
exit 1
