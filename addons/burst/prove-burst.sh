#!/usr/bin/env bash
# The Burst proof: does this repo's suite give the same answer in the cloud as on this machine?
#
#   bash foreman/burst/prove-burst.sh <adapter file> [--skips-ok <n>] <test paths...>
#
# Run it from the repo, when no other session is running tests. It uses machine time on the Daytona account.
# 1. A small fixture, here and in the cloud: each side must report the same failing tests by name, an empty run must be a
#    process failure in both, and no paid key may be visible to a test in the cloud.
# 2. The real suite, once here and twice in the cloud (the second run is balanced with the times of the first).
# The last line is the one for the repo profile's "Burst" row:
#   PROVED <date>: <n> tests, here <s>s, cloud <a>/<b>s on <m> machines (<x>x faster), identical failing IDs (<n>) in 3 runs
#   NOT PROVED <date>: <why>
# The outputs go to $PROOF_DIR (default: a new temp folder); scratch/burst-proof keeps them with the repo, out of git.
# PROVED needs identical failing IDs, the same number of tests, no test that runs here and is skipped there (--skips-ok <n>
# after looking at each of them: a Windows-only test, say), and a cloud run at least twice as fast. Exit 0 only on PROVED.
# A difference is a finding: never re-run it until it agrees.
set -u
adapter=${1:-}; shift || true
skips_ok=0
if [ "${1:-}" = --skips-ok ]; then skips_ok=${2:-0}; shift 2; fi
if [ ! -f "$adapter" ] || [ $# -lt 1 ]; then echo "usage: prove-burst.sh <adapter file> [--skips-ok <n>] <test paths...>"; exit 2; fi
# shellcheck disable=SC1090
source "$adapter" || { echo "cannot source the adapter: $adapter"; exit 2; }
declare -f burst_on >/dev/null || { echo "the adapter doesn't source burst-adapter.sh (its last line)"; exit 2; }
( FOREMAN_BURST=1; burst_on ) || { echo "Burst can't run on this machine: set up .venv-burst first"; exit 2; }
dir=${PROOF_DIR:-$(mktemp -d)}; mkdir -p "$dir" && dir=$(cd "$dir" && pwd) || exit 2   # absolute: the fixture runs cd elsewhere
today=$(date +%Y-%m-%d)
stop() { echo "NOT PROVED $today: $1"; exit 1; }
here()  { FOREMAN_BURST=0 run_tests "$@"; }
cloud() { FOREMAN_BURST=1 FOREMAN_BURST_FORCE=1 run_tests "$@"; }
in_cloud() { grep -q '^===== BURST SUMMARY' "$1"; }

# ---- 1. the fixture ----
mkdir -p "$dir/fx/base" "$dir/fx/head" "$dir/fx/empty"
# its own pytest.ini: pytest stops looking there, so the repo's conftest.py and addopts apply on neither side
for k in base head empty; do printf '[pytest]\n' >"$dir/fx/$k/pytest.ini"; done
body='import os\n\ndef test_a():\n    assert %s\n\ndef test_b():\n    assert %s\n\ndef test_c():\n    assert False\n\ndef test_no_key():\n    assert not [k for k in os.environ if k.endswith("_API_KEY")]\n'
# shellcheck disable=SC2059
printf "$body" False True >"$dir/fx/base/test_fixture.py"
# shellcheck disable=SC2059
printf "$body" True False >"$dir/fx/head/test_fixture.py"
export OPENROUTER_API_KEY="${OPENROUTER_API_KEY:-probe}"
for side in here cloud; do
  for k in base head; do ( cd "$dir/fx/$k" && "$side" "$dir/$side-$k.txt" "$dir/$side-$k.exit" test_fixture.py ); done
  ( cd "$dir/fx/empty" && "$side" "$dir/$side-empty.txt" "$dir/$side-empty.exit" . )
  for k in base head; do ran_ok "$dir/$side-$k.txt" "$dir/$side-$k.exit" || stop "the fixture didn't run ($side): see $dir/$side-$k.txt"; done
  ran_ok "$dir/$side-empty.txt" "$dir/$side-empty.exit" && stop "an empty run passed as a real one ($side)"
  only=$(comm -13 <(failed_ids "$dir/$side-base.txt") <(failed_ids "$dir/$side-head.txt"))
  [ "$only" = "test_fixture.py::test_b" ] || stop "the fixture's head-only failure should be test_b ($side): got '$only'"
done
for k in base head empty; do in_cloud "$dir/cloud-$k.txt" || stop "the cloud gave no answer for the fixture: see the first line of $dir/cloud-$k.txt"; done
grep -q 'FAILED .*test_no_key' "$dir/cloud-base.txt" && stop "a test in the cloud could see an API key"
echo "fixture: the same failures by name here and in the cloud, an empty run is a process failure, no key visible"

# ---- 2. the real suite ----
word() { grep -E '^(=+ )?([0-9]+ [a-z]+|no tests ran)(, [0-9]+ [a-z]+)* in [0-9.]+s' "$1" | tail -n 1 | grep -oE "[0-9]+ $2" | grep -oE '[0-9]+' | head -n 1; }   # -q drops the borders
total() { local n=0 w v; for w in passed failed skipped xfailed xpassed error; do v=$(word "$1" "$w"); n=$((n + ${v:-0})); done; echo "$n"; }
one() {  # <label> <here or cloud> <paths...>
  local label=$1 side=$2 s; shift 2
  s=$(date +%s)
  "$side" "$dir/$label.txt" "$dir/$label.exit" "$@"
  eval "secs_$label=$(($(date +%s) - s))"
  ran_ok "$dir/$label.txt" "$dir/$label.exit" || stop "$label did not really run (exit $(cat "$dir/$label.exit")): see $dir/$label.txt"
  failed_ids "$dir/$label.txt" >"$dir/$label.ids"
  skips=$(word "$dir/$label.txt" skipped)
  eval "skips_$label=${skips:-0}"
  echo "$label: tests=$(total "$dir/$label.txt") failing=$(wc -l <"$dir/$label.ids" | tr -d ' ') skipped=${skips:-0} seconds=$(eval "echo \$secs_$label")"
}
one here here "$@"
# (the loop variable is "leg": an adapter's own functions may use short names such as k)
for leg in cloud1 cloud2; do
  one "$leg" cloud "$@"
  in_cloud "$dir/$leg.txt" || stop "the cloud gave no answer: $(head -n 1 "$dir/$leg.txt")"
  cmp -s "$dir/here.ids" "$dir/$leg.ids" || stop "$leg failed different tests:"$'\n'"$(diff "$dir/here.ids" "$dir/$leg.ids")"
  [ "$(total "$dir/here.txt")" = "$(total "$dir/$leg.txt")" ] || stop "$leg ran $(total "$dir/$leg.txt") tests, this machine $(total "$dir/here.txt")"
  more=$(($(eval "echo \$skips_$leg") - skips_here))
  [ "$more" -le "$skips_ok" ] || stop "$more test(s) run here and are skipped in the cloud. Look at each (pytest -rs); when every one is right, run again with --skips-ok $more"
done
[ $((2 * secs_cloud2)) -le "$secs_here" ] || stop "not worth it: here ${secs_here}s, cloud ${secs_cloud2}s (needs at least 2x)"
m=$(sed -nE 's/^===== BURST SUMMARY: ([0-9]+) machines.*/\1/p' "$dir/cloud2.txt")
x=$(awk -v a="$secs_here" -v b="$secs_cloud2" 'BEGIN { printf "%.1f", (b > 0 ? a / b : 0) }')
echo "PROVED $today: $(total "$dir/here.txt") tests, here ${secs_here}s, cloud ${secs_cloud1}/${secs_cloud2}s on $m machines (${x}x faster), identical failing IDs ($(wc -l <"$dir/here.ids" | tr -d ' ')) in 3 runs"
