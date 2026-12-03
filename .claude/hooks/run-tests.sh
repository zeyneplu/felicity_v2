#!/usr/bin/env bash
# Claude Code Stop hook: a turn may not end while the test suite is failing.
#   exit 0 -> tests pass (or cannot be run here); the turn may end
#   exit 2 -> backend, ml or frontend tests fail; the failing output goes to stderr and is shown to Claude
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

# Each suite: name, directory, python, import check, time limit (s). Total < 2 min.
failures=""
run_suite() {
  local name="$1" dir="$2" py="$3" imports="$4" limit="$5"
  if ! "$py" -c "import $imports" 2>/dev/null; then
    echo "run-tests.sh: $name test dependencies are not installed; skipping $name." >&2
    return 0
  fi
  local out code
  out="$(cd "$dir" && timeout "$limit" "$py" -m pytest -q -x --no-header -p no:cacheprovider 2>&1)"
  code=$?
  [ "$code" -eq 0 ] && return 0
  if [ "$code" -eq 124 ]; then
    failures+="Test gate: $name tests timed out after ${limit}s."$'\n'
  else
    failures+="Test gate: $name tests failed (pytest exit $code). Fix them before ending the turn."$'\n'
  fi
  failures+="$(printf '%s\n' "$out" | tail -n 40)"$'\n'
}

bpy="$root/backend/.venv/bin/python"; [ -x "$bpy" ] || bpy="python3"
run_suite backend "$root/backend" "$bpy" "pytest, fastapi, httpx, PIL, numpy" 40

mpy="$root/ml/.venv/bin/python"
if [ -x "$mpy" ]; then
  run_suite ml "$root/ml" "$mpy" "pytest, keras" 70
else
  echo "run-tests.sh: ml/.venv not found; skipping ml tests (see ml/README.md)." >&2
fi

# Front end (Vitest), when its dependencies are installed.
if [ -d "$root/frontend/node_modules" ]; then
  fout="$(cd "$root/frontend" && timeout 40 npx --no-install vitest run 2>&1)"
  fcode=$?
  if [ "$fcode" -ne 0 ]; then
    failures+="Test gate: frontend tests failed (vitest exit $fcode). Fix them before ending the turn."$'\n'
    failures+="$(printf '%s\n' "$fout" | tail -n 40)"$'\n'
  fi
else
  echo "run-tests.sh: frontend/node_modules not found; skipping frontend tests (cd frontend && npm ci)." >&2
fi

if [ -z "$failures" ]; then
  exit 0
fi
# A non-empty stdout keeps Claude Code from mistaking this for a missing script.
echo "Test gate: tests are failing."
printf '%s' "$failures" >&2
exit 2
