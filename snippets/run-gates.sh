#!/usr/bin/env bash
# Per-task gate capture for one job. Copy it into the day folder as run-gates-<ticket>.sh,
# fill in the CONFIG block and the GATES block, then call it with a task label:
#   bash run-gates-<ticket>.sh t0      (then t1, t2, ... so captures never overwrite each other; t-final at the end)
#
# What it guarantees (SETUP.md section 3):
#   - one <gate>.txt (full output) and one <gate>.exit (the exit code) per gate, in LOG;
#   - a summary.txt with every gate's result, ending "ALL DONE";
#   - every run strips the paid API keys first, and gates run one at a time;
#   - the whole-suite gate (run_full_gate, through the repo's test adapter) runs at t-final,
#     t-final-<n> (a second whole capture at the final head, taken only where CI doesn't run the whole suite) and any label ending in "-full";
#     at t0 it is skipped (main's CI at the branch point is the baseline, METHOD.md section 8 step 6) unless
#     WHOLE_AT_T0=1 (the repo profile's "CI runs the whole suite: no"); at other labels it is skipped because
#     the work order already ran its affected tests (METHOD.md section 7). FULL_EVERY_CAPTURE=1 runs it every
#     time (the repo profile's "Whole suite every work order: yes", for a suite under about 5 minutes);
#     FULL_EVERY_CAPTURE=burst does that only on a machine where the Burst add-on is on (addons/burst/README.md).
# A code area that no gate covers gets its own copy of this file, with gates that name
# that area's tests by explicit path.
set +e

# ---- CONFIG: fill these in for the job -------------------------------------------------
TASK="${1:?task label required, e.g. t0}"
WT="<absolute path to the job's worktree>"
LOG="<absolute path to the day folder>/${TASK}-<ticket>-gates"
MAIN_REF="origin/main"                 # the repo profile's remote and main branch
PAID_KEYS=(OPENROUTER_API_KEY OPENAI_API_KEY ANTHROPIC_API_KEY)   # every paid key the tests could reach
FULL_EVERY_CAPTURE=0                   # 1 = the repo profile says "Whole suite every work order: yes"; burst = it says "with Burst"
WHOLE_AT_T0=0                          # 1 = the repo profile says "CI runs the whole suite: no" (then t0 runs it here)
ADAPTER="<records>/test-adapter.sh"    # the repo's test adapter: the whole-suite gate runs through its run_tests
# -----------------------------------------------------------------------------------------

# a label names one capture: refuse to reuse it, so earlier evidence is never overwritten
if [ -e "$LOG" ]; then echo "capture folder already exists: $LOG (choose a new label)"; exit 3; fi
mkdir -p "$(dirname "$LOG")" && mkdir "$LOG" || { echo "could not create $LOG"; exit 3; }
cd "$WT" || { echo "worktree not found: $WT"; exit 1; }
SUMMARY="$LOG/summary.txt"
: > "$SUMMARY"
STRIP=()
for k in "${PAID_KEYS[@]}"; do STRIP+=(-u "$k"); done

{
  echo "GATE CAPTURE - <ticket> / $TASK"
  echo "worktree: $WT"
  echo "HEAD:     $(git rev-parse --short HEAD)  $(git rev-parse HEAD)"
  echo "$MAIN_REF: $(git rev-parse --short "$MAIN_REF")  $(git rev-parse "$MAIN_REF")"
  echo "started:  $(date -Iseconds)"
  echo "====="
} | tee -a "$SUMMARY"

# "burst": every capture runs the whole suite where this machine's Burst is on, and only the usual ones where it isn't
if [ "$FULL_EVERY_CAPTURE" = burst ]; then
  if ( source "$ADAPTER" && declare -f burst_on && burst_on ) >/dev/null 2>&1; then
    FULL_EVERY_CAPTURE=1; echo "BURST: on, so this capture runs the whole suite" | tee -a "$SUMMARY"
  else
    FULL_EVERY_CAPTURE=0; echo "BURST: off on this machine, so the whole suite runs at the usual captures only" | tee -a "$SUMMARY"
  fi
fi

# run_gate <name> <command...>: capture one gate; never stops the run on a red gate.
run_gate() {
  local name="$1"
  shift
  local start end rc
  start=$(date +%s)
  echo "START $name $(date -Iseconds)" | tee -a "$SUMMARY"
  env "${STRIP[@]}" "$@" > "$LOG/${name}.txt" 2>&1
  rc=$?
  end=$(date +%s)
  echo "$rc" > "$LOG/${name}.exit"
  echo "END $name rc=$rc elapsed=$((end - start))s" | tee -a "$SUMMARY"
  tail -n 20 "$LOG/${name}.txt" | tee -a "$SUMMARY"
  echo "-----" | tee -a "$SUMMARY"
  return 0
}

# run_full_gate <name> <test paths...>: the whole test suite, through the adapter's run_tests (the same command
# line, workers included, as every other run), so base-vs-head can reuse a t-final capture instead of running it
# again. Runs at t-final, t-final-<n> and *-full labels (and t0, t0-<n> with WHOLE_AT_T0=1), or every time with
# FULL_EVERY_CAPTURE=1; otherwise writes no .txt/.exit and records the skip in the summary.
run_full_gate() {
  local name="$1"
  shift
  case "$TASK" in
    t-final|t-final-*|*-full) ;;
    t0|t0-*) if [ "$WHOLE_AT_T0" != 1 ] && [ "$FULL_EVERY_CAPTURE" != 1 ]; then
         echo "SKIP $name (t0: the baseline is main's CI at the branch point, recorded by work order 1)" | tee -a "$SUMMARY"
         return 0
       fi ;;
    *) if [ "$FULL_EVERY_CAPTURE" != 1 ]; then
         echo "SKIP $name (whole suite: t-final and *-full captures only; this work order ran its affected tests)" | tee -a "$SUMMARY"
         return 0
       fi ;;
  esac
  local start end rc
  start=$(date +%s)
  echo "START $name $(date -Iseconds)" | tee -a "$SUMMARY"
  # strip every key this runner lists before the adapter runs (its own no_paid strips only the adapter's list)
  ( unset "${PAID_KEYS[@]}"; source "$ADAPTER" \
    && echo "WORKERS $name: $(if [ -z "${TEST_WORKERS+set}" ]; then echo "not set by this adapter (its own default)"; else echo "${TEST_WORKERS:-1 (no foreman/.test-workers on this machine: one process)}"; fi)" | tee -a "$SUMMARY" \
    && run_tests "$LOG/${name}.txt" "$LOG/${name}.exit" "$@" )
  rc=$(cat "$LOG/${name}.exit" 2>/dev/null || echo "no exit file")
  end=$(date +%s)
  echo "END $name rc=$rc elapsed=$((end - start))s" | tee -a "$SUMMARY"
  echo "PATHS $name: $*" | tee -a "$SUMMARY"
  head -n 1 "$LOG/${name}.txt" 2>/dev/null | grep '^\[burst\]' | tee -a "$SUMMARY"   # Burst: which machines ran it, or why they didn't
  tail -n 20 "$LOG/${name}.txt" | tee -a "$SUMMARY"
  echo "-----" | tee -a "$SUMMARY"
  return 0
}

# ---- GATES: the repo profile's documented gates, one line each, in order -----------------
# Examples (replace with the profile's own commands):
#   run_full_gate g1_tests   tests                     (the whole suite: test paths only; it runs through $ADAPTER)
#   run_gate g1_unit         python -m pytest tests/unit -q -p no:cacheprovider
#   run_gate g2_integration  env TEST_DB_URL="<disposable database only>" python -m pytest tests/integration -q
#   run_gate g3_lint         ruff check src tests
#   run_gate g4_types        mypy src
#   run_gate g5_js           npm test --silent
run_gate g1_example echo "replace the GATES block with the profile's gates"
# -----------------------------------------------------------------------------------------

# Say plainly what these gates do NOT cover, so green is never read as more than it is.
echo "COVERAGE NOTE: <the code areas and test folders no gate above runs>" | tee -a "$SUMMARY"
echo "ALL DONE $(date -Iseconds)" | tee -a "$SUMMARY"
echo "=====" | tee -a "$SUMMARY"
git status --short | tee -a "$SUMMARY"
echo "HEAD after: $(git rev-parse --short HEAD) $(git rev-parse HEAD)" | tee -a "$SUMMARY"
