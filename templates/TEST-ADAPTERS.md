# Test adapters

Every comparison in a work order (base-vs-head, "the failing tests are the baseline's", the foreman's test-first check) compares **stable failing-test IDs**, never a summary line. The repo keeps its adapter as **three Bash functions** in one file, `<records>/test-adapter.sh`, which the repo profile names and every work order sources in its prefix line:

```bash
run_tests  <output file> <exit file> <test paths...>   # runs the tests from the current directory; writes ALL output to <output file> and the exit code to <exit file>
failed_ids <output file>                               # prints one failing-test ID per line, sorted, unique
ran_ok     <output file> <exit file>                   # exit 0 only if the run really ran: tests were collected and the process didn't crash
```

Each function reads **only the files it is given**, so two runs in two worktrees can be compared from anywhere:

```bash
( cd "$BASE" && run_tests "$DAY/bvh/base.txt" "$DAY/bvh/base.exit" <set> )
( cd "$WT"   && run_tests "$DAY/bvh/head.txt" "$DAY/bvh/head.exit" <set> )
ran_ok "$DAY/bvh/base.txt" "$DAY/bvh/base.exit" && ran_ok "$DAY/bvh/head.txt" "$DAY/bvh/head.exit" || echo "PROCESS FAILURE: report it, don't compare"
comm -13 <(failed_ids "$DAY/bvh/base.txt") <(failed_ids "$DAY/bvh/head.txt") > "$DAY/bvh/red_at_head_only.txt"   # must be empty
```

A run that collected nothing or crashed is a **process failure**, reported separately, never an empty failure list.

## Adapter files for common runners

Copy one into `<records>/test-adapter.sh` and adjust the command line. Every adapter starts with the paid-key guard, so no test run can spend money (`RULES.md` money guard). Set `PAID_KEYS` from the repo profile's "Paid keys to strip":

```bash
PAID_KEYS="OPENROUTER_API_KEY OPENAI_API_KEY"   # from the repo profile
# the hang guard: no run outlives TEST_TIMEOUT seconds (the repo profile's "Test time" row: about twice one
# whole-suite run); a run it stops exits 124, which ran_ok reports as a process failure, never a pass
TEST_TIMEOUT="${FOREMAN_TEST_TIMEOUT:-3600}"
no_paid() { local a=() t=(); for k in $PAID_KEYS; do a+=(-u "$k"); done; command -v timeout >/dev/null && t=(timeout --kill-after=30 "$TEST_TIMEOUT"); "${t[@]}" env "${a[@]}" "$@"; }
```

**The hang guard** is there because a test run can hang without failing (a lock never released, a server never started), and a hung run holds the job, and a night shift, for hours with nothing on the screen. `timeout` comes with Git Bash and Linux; on macOS it is `gtimeout` from coreutils, and without either the guard is off (say so in the repo profile).

 Runners that report in JSON write it **next to the output file** (`<output>.json`), so each run has its own.

**pytest**

```bash
# workers per machine: a number in the git-ignored foreman/.test-workers of this machine's main checkout, written only
# after this machine's parallel proof (below); no file = one process. FOREMAN_TEST_WORKERS, if set, wins for one run.
TEST_WORKERS="${FOREMAN_TEST_WORKERS:-$(tr -dc '0-9' 2>/dev/null < "$(git rev-parse --path-format=absolute --git-common-dir 2>/dev/null)/../foreman/.test-workers")}"
run_tests()  { local out=$1 ex=$2; shift 2; no_paid python -m pytest -rfE --durations=30 ${TEST_WORKERS:+-n "$TEST_WORKERS" --dist loadfile} "$@" >"$out" 2>&1; echo $? >"$ex"; }
failed_ids() { grep -E '^(FAILED|ERROR) ' "$1" | cut -d' ' -f2 | sort -u; }
ran_ok()     { local ex; ex=$(cat "$2"); [ "$ex" -le 1 ] && ! grep -qE 'no tests ran|ERROR collecting' "$1"; }   # 0 pass, 1 test failures; 2-5 = interrupted/usage/no tests
```

`--durations=30` ends every output with the 30 slowest tests, so where a run's time goes is always on disk at no extra cost.

**unittest**

```bash
run_tests()  { local out=$1 ex=$2; shift 2; no_paid python -m unittest -v "$@" >"$out" 2>&1; echo $? >"$ex"; }
failed_ids() { grep -E '^(FAIL|ERROR): ' "$1" | sed -E 's/^(FAIL|ERROR): //' | sort -u; }
ran_ok()     { [ "$(cat "$2" 2>/dev/null)" != 124 ] && grep -qE '^Ran [1-9][0-9]* tests?' "$1" && ! grep -qE 'Failed to import test module|^ImportError' "$1"; }
```

**jest** (vitest: the same, with `no_paid npx vitest run --reporter=json --outputFile="$out.json"`)

```bash
run_tests()  { local out=$1 ex=$2; shift 2; no_paid npx jest --json --outputFile="$out.json" "$@" >"$out" 2>&1; echo $? >"$ex"; }
failed_ids() { node -e 'const r=require(require("path").resolve(process.argv[1]+".json"));for(const f of r.testResults)for(const a of f.assertionResults||[])if(a.status==="failed")console.log(f.name+" > "+a.fullName)' "$1" | sort -u; }
ran_ok()     { [ "$(cat "$2" 2>/dev/null)" != 124 ] && node -e 'const r=require(require("path").resolve(process.argv[1]+".json"));process.exit(r.numTotalTests>0&&!r.testResults.some(f=>f.status==="failed"&&!(f.assertionResults||[]).length)?0:1)' "$1"; }
```

**go test**

```bash
run_tests()  { local out=$1 ex=$2; shift 2; no_paid go test -json "$@" >"$out" 2>&1; echo $? >"$ex"; }
failed_ids() { grep '"Action":"fail"' "$1" | grep '"Test":' | sed -E 's/.*"Package":"([^"]*)".*"Test":"([^"]*)".*/\1 \2/' | sort -u; }
ran_ok()     { [ "$(cat "$2" 2>/dev/null)" != 124 ] && grep -q '"Action":"run"' "$1" && ! grep -qE '\[(build|setup) failed\]' "$1"; }
```

**cargo test**

```bash
run_tests()  { local out=$1 ex=$2; shift 2; no_paid cargo test --no-fail-fast "$@" >"$out" 2>&1; echo $? >"$ex"; }
failed_ids() { grep -E '^test .* \.\.\. FAILED$' "$1" | awk '{print $2}' | sort -u; }
ran_ok()     { [ "$(cat "$2" 2>/dev/null)" != 124 ] && grep -qE '^running [1-9]' "$1" && ! grep -q 'error: could not compile' "$1"; }
```

**Another runner:** write the same three functions, then **prove the adapter** before the first job: two fixture runs where base and head fail **different** tests (same count), and `comm -13` must print the head-only one. Record the proof in the repo profile.

## Affected tests (each work order, and base-vs-head run 1)

- **Python:** `python snippets/import_scan.py [--root <test root> ...] <touched module> ...` derives the test modules that import a touched module, including relative imports, src layouts, sibling tests and helper modules. It prints one path per line, then `COUNT <n>`; the list without that last line is the **affected set**.
- **Any other stack, or anything the scan can't see** (dynamic imports, plugins, fixtures): run the **whole affected suite** and say so in the report. An empty derived set is never proof on its own.
- **Each work order** runs its affected set once before any change (`BEFORE`) and once after, with its new tests (`AFFECTED`), not the whole suite (`WORK-ORDER.txt`); the whole suite runs once, at the final head (`METHOD.md` §7 and §8 step 6). After must equal before: the same failing-test IDs, and the passed count up by exactly the new tests.
- **A big set runs once, as the whole suite.** When the set holds more than half the suite's test files (a core module that most tests import), running it before and after would cost nearly two whole runs. The work order then runs the whole suite once, with no `BEFORE`, and compares it with the previous work order's whole-suite output if there is one (the same failing IDs, the passed count up by exactly the new tests); a test red in it that no earlier output covers is re-run alone in the base worktree and labelled (`templates/BASE-VS-HEAD.txt` 1.4). Measured on one project's job: its core module's set was 24 to 28 of 45 test files, 66 to 88% of a run's time.
- **The whole test folder instead** when the derived set is empty, when the work order touches a conftest, a fixture, a test helper or a file the scan can't follow (data, SQL, config), or for a stack the scan can't read.
- **A fast suite keeps the whole suite every work order.** When one whole-suite run takes under about 5 minutes, the repo profile says "Whole suite every work order: yes" and `AFFECTED` is the whole test folder. The rule follows the measured time, with this machine's workers. Where only the Burst add-on brings it under 5 minutes, the profile says `with Burst` instead: `AFFECTED` stays the affected set, and each capture runs the whole suite in the cloud (`FULL_EVERY_CAPTURE=burst` in the gate runner).

## While the builder iterates

Between `BEFORE` and B.2 a builder edits and re-runs, often many times. **Those runs are for the builder, never evidence,** and they are where a job's time leaks: on one project's job, 1 to 3 slow test files run here in an edit-fix loop took 4 to 6.5 minutes a run, four times the whole suite in Burst, about an hour over 100+ runs. The work order gives the builder `TRY` (`WORK-ORDER.txt`):

- **While iterating, the narrowest check:** one test (`file::test`, or `-k <name>` with its file), under about 30 s. A run over 60 s here is never repeated to debug.
- **A wider check before B.2** runs 4 test files or more, or the files `burst.json`'s `slow_paths` names (Burst, below), so Burst takes it where it is on. Without Burst, it is `AFFECTED` once, not a loop.
- **When no check runs under 60 s here** (one test behind a slow fixture, say), the builder runs the narrowest one once per change it makes, never in a loop, and lists those runs in its report; the foreman then names a faster check or proposes the file for `slow_paths`.
- **Database, other service and coverage runs stay on this machine**, whatever the work order says: the adapter decides where a run goes (Burst, below).
- **The foreman sees the leak:** `python snippets/run_times.py "$DAY/wo<m>" --slow-local` lists every run here over 60 s, slowest first, marks the `TRY` runs, and prints nothing when there is none. The `TRY` runs on it are the loop to fix; `NEW`, `BEFORE` and `AFFECTED` once each belong on it and are fine. Over a day folder, `--service <capture name>` leaves a service gate's captures out.

None of this changes a check: `NEW`, `BEFORE`, `AFFECTED`, the coverage gate, the probes and every capture run exactly as before (`METHOD.md` §7f).

## Slow tests stay out of the gate

A test that takes minutes by design (a load or soak test, a long live check) gets a marker (`@pytest.mark.load`, a jest project, a Go build tag) and the whole-suite gate leaves it out (`-m "not load"`). It still runs: by hand, on a named command the repo profile's Gates row records, when the job touches what it measures. A slow test that is really a slow unit test (a sleep, a real network call) is a finding to fix, not a test to move out.

## Speed: one suite at a time, several workers in it

Runs never overlap (`RULES.md`), but one run may use several processes. A serial pytest run on a 12-core machine uses one core; with workers it can be several times faster. Most other runners already do this (jest, vitest, go test and cargo test run in parallel by default).

**pytest:** `pytest-xdist` (a dev dependency), switched on **per machine**: the worker count goes in the git-ignored `foreman/.test-workers` of that machine's main checkout, which the adapter reads (no file: one process). A PC and a server have different core counts, so each proves its own number. **Only after the parallel proof**, because tests that share something (a file outside `tmp_path`, a port, one disposable database, the process environment) can pass alone and fail side by side:

```bash
bash snippets/parallel_proof.sh "<records>/test-adapter.sh" <workers, e.g. 6> <test paths...>
```

It runs the suite once with one process and three times with the workers, and prints **PROVED** only when all four runs really ran with **identical failing-test IDs** and the parallel runs are at least twice as fast. Record its last line in the repo profile ("Parallel workers"), then write the number into that machine's `foreman/.test-workers` (add `foreman/.test-workers` to `.gitignore` if git doesn't ignore it yet). Run it when no other session is running tests.

**A test that differs side by side** is a finding, never retried to green. The adapter's `--dist loadfile` keeps every test of one file on one worker, in order, so tests that share something within a file are safe. Tests in **different files** that share something (one disposable database, a fixed file or port) either move into one file or stop sharing it (`tmp_path`, a free port, a database per worker), then prove again. A test that only fails under load (a timing assertion) is fixed, not grouped.

**A throwaway database is often the slow part.** Two changes cut its cost without touching product code; prove again after either (`templates/REPO-PROFILE.md`, "Parallel workers"):

- **Keep it in memory, with no crash-safety flushes.** Its data is thrown away anyway. Postgres: the disposable container gets its data folder on `tmpfs` with a size cap (`docker run --tmpfs <data dir>:size=1g`; the data dir is the image's `PGDATA`, which moved in Postgres 18) and `-c fsync=off -c full_page_writes=off` on its command line, plus `-c max_wal_size=256MB` to keep the write-ahead log inside the size cap. Leave `synchronous_commit` alone: with `fsync` off it saves almost nothing. In GitHub Actions the same go in the service's `options: --tmpfs ...` and `command:` (both in the workflow syntax, checked 2026-12-07). Only ever on the disposable server's own command line: never `ALTER SYSTEM`, which persists, and on the wrong server would switch off crash safety on a shared database for good (`RULES.md`, "Safety on the test machine").
- **Build the schema once, clone it per test.** When each test gets a fresh migrated database, migrate one template per worker and clone it for each test (Postgres: `CREATE DATABASE <name> TEMPLATE <template>`, outside a transaction, with no connection open to the template), and drop each clone when its test ends: clones left behind fill a size-capped `tmpfs`, and "No space left on device" then looks like a product failure. The migration tests still run from an empty database. Workers times each worker's connection pool must fit the server's `max_connections`.

Measured on one project's job (Postgres 17, 1,570 tests, both changes together, no product code edited): its isolation suite on 2 workers went from 564.6s to 198.0s, its whole database suite from about 20m52s to 8m23s (151 MB of data at the peak), and its CI database job from a timeout at 25m18s to green in 16m01s.

**A trap, checked 2026-11-10:** `@pytest.mark.xdist_group` with `--dist loadgroup` silently does nothing with pytest 9.2 and pytest-xdist 3.8 (the grouped tests still ran on two workers and clashed); it works on pytest 8.4. Don't rely on it without the proof.

**CI:** the same switch in the workflow's test step (`-n <workers> --dist loadfile`) once the proof holds on the CI runner's shape with that same worker count; prove the number CI will use. A hosted runner gives each job its own machine, so `-n` fits that machine's cores. Where several jobs can run at once on one self-hosted machine, the **sum** of their worker counts must fit its cores (on 6 cores, `-n 4` for one job and `-n 2` for the other, leaving room for a database container if there is one), proved with both running: jobs that oversubscribe one machine starve each other into timeouts.

## Burst: the suite on many rented machines (optional add-on, pytest only)

For a suite that is still over 5 minutes with this machine's workers on. `/f-setup` offers it and never installs it without a yes: the code is uploaded to Daytona, and it needs the owner's account and key (`addons/burst/README.md` in the package). It adds **one last line** to the repo's adapter and changes nothing above it:

```bash
. "$(dirname "${BASH_SOURCE[0]:-$0}")/burst/burst-adapter.sh"   # Burst (the add-on): delete this line to take it out
```

- **The three functions keep their contract.** `run_tests` writes the same two files, the output ends with pytest's own closing line, and `failed_ids` and `ran_ok` read it unchanged. With the switch off (no `foreman/.burst` on this machine), `run_tests` is the adapter's own.
- **Where a run happens is the adapter's decision, never the work order's:** 4 test files or more go to the cloud, and so do the files `slow_paths` names; a few other files, a service or database run and a coverage run stay here. When the cloud can't give a whole answer, the tests run here and the first line says why. `FOREMAN_BURST=0` or `1` decides for one run.
- **A flag in `run_tests` goes in `burst.json` too.** The cloud runs pytest with `pytest_args` from `foreman/burst/burst.json`, never the adapter's own line, so a flag the adapter adds (`-m "not load"`, `-p no:randomly`) keeps every run here until `pytest_args` has it. `init` copies them; a later change to `run_tests` needs the same change there, and the proof again.
- **Slow files you iterate on: `slow_paths`.** A whole test file or folder that `slow_paths` in `burst.json` names goes to the cloud even alone, its tests spread over every machine, so a slow harness or exam file you re-run while fixing it takes about what the whole suite takes there. A single test (`file::test`), a `-k` pick, a service test and a coverage run still stay here. A file goes in on the owner's yes, like every `burst.json` change, and stays only if the proof on that file alone, run after adding it, prints PROVED (`prove-burst.sh foreman/test-adapter.sh <the file>`): listed, it runs spread over the machines in the proof, as it will every time. Anything else takes it out again.
- **Mutation probes:** `run_probes <output file> <exit file> <probe harness> [P01 ...]` runs each probe on its own machine, with the harness's own verdicts. With Burst off it runs the harness here, one probe after another.
- **Only after the proof:** `bash foreman/burst/prove-burst.sh foreman/test-adapter.sh <test paths>` runs the suite once here and twice in the cloud, and prints **PROVED** only with identical failing-test IDs and the same number of tests.
- **Tests that lean on each other show up.** A test that passes only after another one has run fails once they land on different machines. That is a finding about the test: fix it, never retry it to green.

**When to think about it:** `python snippets/run_times.py <captures folder> --suggest` prints one line when there is something to gain, and nothing otherwise. This machine's own workers come first, because they are free.

## Coverage and the old-code check

- **Branch coverage** (`WORK-ORDER.txt` B.2a): the profile names the command, e.g. pytest `--cov=<module> --cov-branch --cov-report=term-missing`, `coverage run --branch -m unittest` + `coverage report -m`, jest `--coverage`, `go test -coverprofile`, `cargo llvm-cov`.
- **Running new tests against the previous commit's code** (the foreman's test-first check): the profile names how. Python: a scratch copy of the old package placed first on `PYTHONPATH`. Elsewhere: a throwaway worktree at the previous commit with only the new test files copied in. **A control run first:** the same layout holding head's code must pass the same tests, or the old-code failure proves nothing. A copy that lacks something the code needs at run time (a sibling folder of data or assets, an untracked or git-ignored file a fresh worktree doesn't have, a path that breaks on a space) fails for the wrong reason and looks like test-first proof. The old-code failure's first error must name the missing behaviour: a module or name the work order itself adds counts, a file, folder or path that head's code also needs doesn't (the control run catches those). Python: check that `<package>.__file__` points into the copy (pytest's `pythonpath` setting, its rootdir insertion or the current folder can put head's package ahead of `PYTHONPATH`, and an unquoted `-o pythonpath=` path with a space is split in two).
