#!/usr/bin/env bash
# Every test, or the files named. Prints only what failed, and the totals.
cd "$(dirname "$0")" || exit 1
[ $# -gt 0 ] || set -- test/*.test.mjs
node --test --test-reporter=tap "$@" > "${TMPDIR:-/tmp}/crew-tests.$$" 2>&1; code=$?
grep -A14 -E '^ *not ok' "${TMPDIR:-/tmp}/crew-tests.$$" | grep -vE '^ *(---|\.\.\.|duration_ms|type:|stack:|at |code:|name:|operator:)' | head -120
grep -E '^# (tests|pass|fail|skipped|duration_ms)' "${TMPDIR:-/tmp}/crew-tests.$$"; rm -f "${TMPDIR:-/tmp}/crew-tests.$$"; exit $code
