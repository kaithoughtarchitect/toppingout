# Burst for the repo's test adapter (pytest). Sourced by the adapter's last line:
#
#   . "$(dirname "${BASH_SOURCE[0]:-$0}")/burst/burst-adapter.sh"
#
# It wraps the adapter's own run_tests and changes nothing else: failed_ids, ran_ok and every work order stay as they are.
#   switch off (the default): run_tests is the adapter's own, word for word.
#   switch on: a big run goes to the cloud; a few files, a database run or a coverage run stays here; and when the cloud
#     can't give a whole answer, the tests run here, with the reason on the output's first line. The cloud runs pytest
#     with burst.json's pytest_args, so a flag the adapter's own run_tests adds keeps every run here until it is there too.
# The switch is per machine: "1" in the git-ignored foreman/.burst of the main checkout. No file = off.
# FOREMAN_BURST=1 or 0 in the environment wins for one run. FOREMAN_BURST_FORCE=1 sends small runs too (the proof does).

BURST_HOME="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" && pwd)"
BURST_STATE=""
BURST_PY="${FOREMAN_BURST_PY:-}"

# sets BURST_STATE (the main checkout's foreman/) and BURST_PY (the main checkout's .venv-burst); a worktree has neither
_burst_where() {
  local main prefix
  main="$(git -C "$BURST_HOME" rev-parse --path-format=absolute --git-common-dir 2>/dev/null)/.."
  prefix="$(git -C "$BURST_HOME" rev-parse --show-prefix 2>/dev/null)"
  if [ "$main" = "/.." ]; then main="$BURST_HOME/../.."; prefix="foreman/burst/"; fi
  BURST_STATE="$main/${prefix%burst/}"
  if [ -z "$BURST_PY" ]; then
    BURST_PY="$main/.venv-burst/Scripts/python.exe"
    [ -x "$BURST_PY" ] || BURST_PY="$main/.venv-burst/bin/python"
  fi
}

# is Burst on for this machine, and able to run? (the gate runner asks this too)
burst_on() {
  [ "${FOREMAN_BURST:-}" = 0 ] && return 1
  _burst_where
  if [ "${FOREMAN_BURST:-}" != 1 ]; then
    [ "$(tr -dc '0-9' 2>/dev/null <"$BURST_STATE/.burst")" = 1 ] || return 1
  fi
  [ -x "$BURST_PY" ] && return 0
  echo "BURST: the switch is on, but .venv-burst isn't set up on this machine: running here" >&2
  return 1
}

# keep the adapter's own run_tests under another name (once: sourcing this file again must not wrap the wrapper)
if ! declare -f run_tests 2>/dev/null | grep -q _burst_here; then
  eval "$(declare -f run_tests | sed '1s/run_tests/_burst_here/')"
fi

run_tests() {
  local out=$1 ex=$2 rc=76 log="$1.burst.log" limit="${TEST_TIMEOUT:-3600}" why="" own
  shift 2
  if burst_on; then
    rm -f "$out" "$ex"
    [ "$limit" -gt 180 ] && limit=$((limit - 90))   # it stops and deletes its machines before the hang guard would kill it
    own="$(declare -f _burst_here)"                 # the adapter's own pytest flags: a cloud run needs them in burst.json too
    if declare -f no_paid >/dev/null; then
      no_paid "$BURST_PY" "$BURST_HOME/burst_pytest.py" --cwd "$PWD" --state "$BURST_STATE" --timeout "$limit" --adapter "$own" --out "$out" --exit-file "$ex" -- "$@" >"$log" 2>&1
    else
      "$BURST_PY" "$BURST_HOME/burst_pytest.py" --cwd "$PWD" --state "$BURST_STATE" --timeout "$limit" --adapter "$own" --out "$out" --exit-file "$ex" -- "$@" >"$log" 2>&1
    fi
    rc=$?
    if [ "$rc" = 0 ] && [ -s "$ex" ]; then rm -f "$log"; return 0; fi
    if [ "$rc" != 76 ]; then
      why="$(sed -n 's/^\[burst\] NO ANSWER: //p' "$log" | head -n 1 | cut -c1-300)"
      echo "BURST: no answer from the cloud (${why:-exit $rc}): running here. Log: $log" >&2
    else
      # a run sent on purpose (the proof) says why it stayed; any other quietly runs here, as without Burst
      [ "${FOREMAN_BURST_FORCE:-}" = 1 ] && why="$(sed -n 's/^\[burst\] STAYS HERE: //p' "$log" | head -n 1 | cut -c1-300)"
      rm -f "$log"
    fi
  fi
  _burst_here "$out" "$ex" "$@"
  if [ "$rc" != 76 ] && [ -f "$out" ]; then
    { echo "[burst] ran on this machine: the cloud gave no answer (${why:-exit $rc})"; cat "$out"; } >"$out.part" && mv -f "$out.part" "$out"
  elif [ -n "$why" ] && [ -f "$out" ]; then
    { echo "[burst] ran on this machine: $why"; cat "$out"; } >"$out.part" && mv -f "$out.part" "$out"
  fi
  return 0
}

# run_probes <output file> <exit file> <probe harness> [P01 ...]: the job's mutation probes, side by side in the cloud when
# Burst is on, else (or when the cloud can't answer) the harness itself, one probe after another, as without Burst
run_probes() {
  local out=$1 ex=$2 rc=76 why=""; shift 2
  if burst_on; then
    "$BURST_PY" "$BURST_HOME/burst_probes.py" "$@" --cwd "$PWD" >"$out" 2>&1; rc=$?
    [ "$rc" = 75 ] && why="$(sed -n 's/^\[burst\] NO ANSWER: //p' "$out" | head -n 1 | cut -c1-300)"
  fi
  if [ "$rc" = 75 ] || [ "$rc" = 76 ]; then
    if [ "$rc" = 75 ]; then echo "[burst] ran on this machine: the cloud gave no answer (${why:-exit 75})" >"$out"; else : >"$out"; fi
    if declare -f no_paid >/dev/null; then no_paid "${AGENT_PY:-python}" "$@" >>"$out" 2>&1; else "${AGENT_PY:-python}" "$@" >>"$out" 2>&1; fi
    rc=$?
  fi
  echo "$rc" >"$ex"
}
