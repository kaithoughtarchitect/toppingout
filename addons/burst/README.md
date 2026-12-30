# Burst add-on

For a pytest suite that is slow even with this machine's own workers on. Burst runs the suite on many rented machines at once, each taking a share of the tests, and gives back one answer. **Off unless you say yes twice:** once to install it, once to the upload after seeing the file list. That second yes covers later runs too: each sends the files that changed since, new ones included, by the rules below. A project without it runs its tests exactly as before.

Measured on one project's job (9,672 tests): 9 min 23 s on one 4-core machine, 1 min 33 s on 25 machines, with the same failing tests.

**What you agree to**

- **Your code leaves this machine.** The repo's files are uploaded to [Daytona](https://www.daytona.io), a company that rents the machines. They are started in Daytona's EU region. Its docs don't say where the uploaded copy is stored.
- **It needs your Daytona account and key.**
- **It costs machine time.** The run above used 1,712 machine-seconds, about $0.16 at the prices listed on 2026-12-15.
- **A new account is smaller.** On 2026-12-15 the first tier allowed 10 cores, 10 to 20 GB of memory and 30 GB of disk at once. Five small machines fit, and on that project they ran the suite in 4 min 22 s instead of 15 min 13 s. `init` writes those numbers (`"machines": 5, "workers": 2, "cpu": 2, "memory": 2, "disk": 4`). The 25 machines above need the second tier (100 cores), which asks for a linked card and a $25 top-up: then `25, 4, 4, 8, 10`, and `build --replace`.

## The parts

| Part | Installed to | What it does |
|---|---|---|
| `burst-adapter.sh` | `foreman/burst/` | the one line added to your test adapter loads it. It decides, run by run: the cloud or here |
| `burst_pytest.py`, `burst_plugin.py` | `foreman/burst/` | split the suite, run it, and prove that every test ran on exactly one machine before giving an answer |
| `burst_probes.py` | `foreman/burst/` | a job's mutation probes, each on its own machine (`run_probes` in the adapter) |
| `burst_files.py` | `foreman/burst/` | what may be uploaded, and what never is |
| `burst_cloud.py` | `foreman/burst/` | starts the machines and deletes every one |
| `burst_snapshot.py` | `foreman/burst/` | the setup commands: `init`, `files`, `yes`, `build`, `check`, `machines`, `remove` |
| `prove-burst.sh` | `foreman/burst/` | the proof: the same failing tests here and in the cloud, or the switch stays off |
| `requirements-burst.txt` | `foreman/burst/` | the Daytona client, for its own `.venv-burst`, never your project's requirements |
| `burst.json` | `foreman/burst/`, written by `init` | your settings. An upgrade never touches it |

**Needs** Python 3.10 or later on this machine, Bash, and a pytest suite. Other test runners stay on this machine.

## What goes to the cloud, and what stays

| Run | Where |
|---|---|
| 4 test files or more | the cloud |
| 1 to 3 test files, or a `-k` pick | here: it would finish before the machines had started |
| a whole test file or folder that `slow_paths` in `burst.json` names, even one | the cloud, its tests spread over every machine: for a slow file you re-run while fixing it. A file goes in on your yes, and stays only if the proof on that file alone, run after adding it, prints PROVED: `PROOF_DIR="$PWD/scratch/burst-proof" bash foreman/burst/prove-burst.sh foreman/test-adapter.sh <the file>`. Listed, it runs spread in the proof, as it will every time. A single test (`file::test`) or a `-k` pick of it stays here |
| tests that need a service on this machine: a marker in `keep_local_markers` that a test file or `conftest.py` of the run names, unless the run's `-m` (or the ini's `addopts`) leaves it out; or a variable in `keep_local_env` that is set | here, always. So a marker goes in `keep_local_markers` only when its tests fail without the service; tests that skip without it need only their variable in `keep_local_env` |
| coverage, `--lf`, a debugger, one process asked for | here, always |
| a pytest flag the adapter's own `run_tests` adds that `pytest_args` in `burst.json` lacks (`-m "not load"`, `-p no:randomly`) | here, always: the cloud runs pytest with `pytest_args`, never the adapter's own line. `init` copies them |
| the cloud can't give a whole answer (no room, a lost machine, no snapshot, starting the machines took the run's time) | here, and the output's first line says why |

A run only counts when every machine finished and the parts add up to the whole suite. Anything less is thrown away and the tests run here. `python foreman/burst/burst_pytest.py --why -- <test paths>` says where a run would go, and why.

## What is never uploaded

- Anything git ignores.
- Secrets, tracked or not: `.env` files and names ending in `.env`, such as `prod.env` (except examples: `.env.example`, `prod.env.sample`), keys and certificates, `auth.json`, cloud credentials.
- Local databases, media and caches. A test that needs a small fixture database: name it in `allow_data`.
- Links that lead out of the repo or to any of these.
- Your job records (`foreman/`, `work-sessions/`, `scratch/`) and any other folder in `skip`, with two exceptions: a page that your `docs/` link to, and a file that a test names (below). On one project the day folders were 914 MB of the 980.
- Anything you list in `never_upload`.

**A file a test names goes, even from a skipped folder,** so a test that reads it passes in the cloud as it does here. A test names a file when a test file or `conftest.py` that is itself sent writes the path out, from the repo's root or from the test's own folder: as one text (`"foreman/designs/page.html"`), or joined (`ROOT / "foreman" / "designs" / "page.html"`, `os.path.join`, `+`). A part worked out when the test runs (`f"foreman/designs/{name}"`) counts only when the whole path is a file in the repo and each such part is a text in that same test file, as in `for name in ("page.html", "card.css")`. Only those files go, never the folder around them, and `skip` is the only rule this gets past: a secret, a local database or anything in `never_upload` stays here whatever a test names. `files` lists them.

Not found this way: a name read at run time (a folder listing, a glob, an environment variable), a name kept in another file or in a `%` or `.format` text, and a file that only the code under test opens. Such a test fails in the cloud with a `FileNotFoundError`, and the run's output then says, above its summary, which missing files `skip` kept on this machine, so nobody takes it for a fault in the code. Write the path out in the test, or take the folder out of `skip`.

**These rules go by a file's name and place, not its text.** A key typed inside a code file would go along. `files` names any file holding text shaped like a known kind of key (it never prints the text), but it can't know every kind: read the list before you say yes, and keep keys in `.env`.

`python foreman/burst/burst_snapshot.py files --all` prints both lists and sends nothing. None of this computer's environment variables are sent: a machine gets only what `env` in `burst.json` names, and a name that looks like a key is refused there.

## Set it up

`/f-setup` does this (Step 1d). By hand, from the repo:

```bash
node <package>/skills/f-setup/install.mjs --repo . --addon burst
python -m venv .venv-burst
.venv-burst/Scripts/python -m pip install -r foreman/burst/requirements-burst.txt   # macOS and Linux: .venv-burst/bin/python
python foreman/burst/burst_snapshot.py init      # then check every line of foreman/burst/burst.json, and every folder it says is big
python foreman/burst/burst_snapshot.py files     # what would be uploaded (--all: every file)
python foreman/burst/burst_snapshot.py yes "<your words>"
```

Put a Daytona key in `~/.daytona_api_key` yourself (one that can manage sandboxes and snapshots, nothing else), then:

```bash
.venv-burst/Scripts/python foreman/burst/burst_snapshot.py build     # uploads the repo and installs its dependencies
echo '. "$(dirname "${BASH_SOURCE[0]:-$0}")/burst/burst-adapter.sh"   # Burst (the add-on): delete this line to take it out' >> foreman/test-adapter.sh
PROOF_DIR="$PWD/scratch/burst-proof" bash foreman/burst/prove-burst.sh foreman/test-adapter.sh <test paths>
echo 1 > foreman/.burst                                              # only after PROVED
```

The adapter line goes last, after the adapter's own functions. `foreman/.burst` is this machine's switch and git ignores it, so every machine proves itself and switches itself on.

## Day to day

- **One run the other way:** `FOREMAN_BURST=0` runs it here, `FOREMAN_BURST=1` in the cloud.
- **After a dependency change** nothing breaks: each machine reinstalls first, and the output says so. `build --replace` saves that time again.
- **Two weeks unused:** Daytona puts the snapshot to sleep, and the next run wakes it.
- **Is anything still running?** `burst_snapshot.py machines`, run with the same `.venv-burst` Python, lists this project's machines, and `--delete` removes them. Every run deletes its own, also when it is stopped, and each machine has an end time in case this computer dies mid-run.

## Turn it off

| How far | Do |
|---|---|
| this machine | delete `foreman/.burst` |
| the project | delete the Burst line from `foreman/test-adapter.sh` |
| the uploaded code | `.venv-burst/Scripts/python foreman/burst/burst_snapshot.py remove` (macOS and Linux: `.venv-burst/bin/python`) deletes the snapshot, and says so. Daytona bills a snapshot's storage for as long as it exists |

## Limits worth knowing

- **Tests that depend on order or on each other show up.** Split across machines, a test that needed another one to run first fails. That is a real fault in the test: fix it, never retry it to green.
- **The machines run Linux, as root, with no `.git` folder.** A test that reads git history, needs a `.pem` fixture or expects not to be root fails there, and the proof says so. Keep it here with a marker in `keep_local_markers`, or write the fixture at test time.
- **A dependency your requirements don't pin can install a newer version in the cloud** than the one on your PC, and fail tests there. On one project it was a library pulled in by another one. Pin it in your requirements; the proof shows it as a difference.
- **A Windows checkout is sent with Linux line endings,** as a Linux checkout would have them.
- **CI stays as it is.** Burst replaces runs on your machine, never the run on the pull request.
