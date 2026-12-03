#!/usr/bin/env bash
# Claude Code Stop hook: a turn may not end while the test suite is failing.
#   exit 0 -> tests pass (or cannot be run here); the turn may end
#   exit 2 -> tests fail; the failing output goes to stderr and is shown to Claude
# Reads the hook's JSON from stdin and exits 0 at once when stop_hook_active is
# true, so a failing suite blocks a stop once instead of looping forever.
set -u

input="$(cat 2>/dev/null || true)"
if printf '%s' "$input" | python3 -c '
import json, sys
try:
    sys.exit(0 if json.load(sys.stdin).get("stop_hook_active") is True else 1)
except Exception:
    sys.exit(1)
' 2>/dev/null; then
  exit 0
fi

root="${CLAUDE_PROJECT_DIR:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)}"
backend="$root/backend"

py="$backend/.venv/bin/python"
[ -x "$py" ] || py="python3"
if ! "$py" -c 'import pytest, fastapi, httpx' 2>/dev/null; then
  echo "run-tests.sh: backend test dependencies are not installed; skipping the gate." >&2
  echo "  Install: cd backend && python -m venv .venv && .venv/bin/pip install -r requirements-dev.txt" >&2
  exit 0
fi

# Hard cap so the hook always finishes in well under two minutes.
out="$(cd "$backend" && timeout 100 "$py" -m pytest -q -x --no-header -p no:cacheprovider 2>&1)"
code=$?
if [ "$code" -eq 0 ]; then
  exit 0
fi

# A non-empty stdout keeps Claude Code from mistaking this for a missing script.
echo "Test gate: backend tests are failing."
{
  if [ "$code" -eq 124 ]; then
    echo "Test gate: backend tests timed out after 100s."
  else
    echo "Test gate: backend tests failed (pytest exit $code). Fix them before ending the turn."
  fi
  printf '%s\n' "$out" | tail -n 60
} >&2
exit 2
