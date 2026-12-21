"""Tests for the Burst add-on:  python addons/burst/test_burst.py

Offline: a stand-in plays Daytona, so nothing is uploaded and no machine time is used. Stdlib only, except the last class,
which runs the real pytest plugin when pytest, pytest-xdist and pytest-split are installed (CI installs them).
"""
import asyncio
import contextlib
import importlib.util
import io
import itertools
import json
import os
import shutil
import base64
import hashlib
import signal
import string
import subprocess
import sys
import tarfile
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import burst_cloud as bc  # noqa: E402
import burst_files as bf  # noqa: E402
import burst_probes as bb  # noqa: E402
import burst_pytest as bp  # noqa: E402
import burst_snapshot as bs  # noqa: E402

SNIPPET = HERE.parents[1] / "snippets" / "mutation_probes.py"
GIT_BASH = r"C:\Program Files\Git\bin\bash.exe"        # on Windows a bare "bash" can be the Linux subsystem's
BASH = GIT_BASH if os.path.isfile(GIT_BASH) else shutil.which("bash")


def settings(**kw):
    return bf.settings_from({"project": "shop", "owner_yes": "yes", "packages": ["-"], **kw})


class Tmp(unittest.TestCase):
    def setUp(self):
        self.d = Path(os.path.realpath(tempfile.mkdtemp()))
        patch = mock.patch.object(bc, "cache_path", lambda i: self.d / "cache" / f"{i}.json")
        patch.start()
        self.addCleanup(patch.stop)
        self.addCleanup(shutil.rmtree, self.d, ignore_errors=True)

    def put(self, rel, data="x\n"):
        p = self.d / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))
        return p

    def repo(self, files, name="repo"):
        root = self.d / name
        for rel, data in files.items():
            self.put(f"{name}/{rel}", data)
        root.mkdir(exist_ok=True)
        self.git("init", "-q", root=root)
        for k, v in (("user.email", "t@t"), ("user.name", "t"), ("core.autocrlf", "false"), ("core.hooksPath", "")):
            self.git("config", k, v, root=root)
        self.git("add", "-A", root=root)
        self.git("commit", "-q", "-m", "one", root=root)
        return root

    def git(self, *a, root):
        subprocess.run(["git", "-C", str(root), *a], check=True, capture_output=True)


# ---- what may leave the machine -------------------------------------------------------------------------------------

class Files(Tmp):
    def test_secrets_and_caches_never_go(self):
        for rel in (".env", "./.env", "a/.env.local", "a/.ENV", ".env.production", ".secrets/t.json", ".secrets", "certs/Server.PEM", "k.key", "k.p12",
                    "k.pfx", ".npmrc", "a/.netrc", "id_rsa", "x/credentials.json", "auth.json", "models-store.json", ".daytona_api_key", ".aws/config",
                    ".git/config", ".venv/x.py", ".venv-burst/x.py", "a/node_modules/x.js", "a/__pycache__/x.pyc", "prod.tfvars",
                    ".claude/settings.local.json", ".claude/worktrees/w/a.py", "../up.py", "/etc/passwd", "C:/x.py", ".burst/seed.json", "",
                    "deploy/prod.env", "docker/db.env", "local.env.backup", "a/Staging.ENV"):
            self.assertTrue(bf.never(rel), rel)
        for rel in (".env.example", "a/.env.sample", "src/env.py", "src/keys.py", ".claude/skills/deep/SKILL.md", ".agents/skills/deep/SKILL.md", "src/auth/json.py",
                    "deploy/prod.env.example", "x.env.template", "environment.yml", "tests/test_env.py"):
            self.assertEqual(bf.never(rel), "", rel)

    def test_the_owners_lists(self):
        s = settings(never_upload=["docs/private/", "*.xlsx"], allow_data=["tests/data/*.sqlite"])
        self.assertEqual(bf.refusal("docs/private/a.md", s), "never_upload")
        self.assertEqual(bf.refusal("a/B.XLSX", s), "never_upload")
        self.assertEqual(bf.refusal("foreman/jobs/a.md", s), "skip")
        self.assertEqual(bf.refusal("work-sessions/December-2026/Work-2026-12-15/t0-gates/g1.txt", s), "skip")   # the day folders: often most of a repo
        self.assertEqual(bf.refusal("foreman/jobs/a.md", s, {"foreman/jobs/a.md"}), "")
        self.assertEqual(bf.refusal("data/local.sqlite", s), "local data")
        self.assertEqual(bf.refusal("tests/data/a.sqlite", s), "")
        self.assertEqual(bf.refusal("tests/data/.env", settings(allow_data=["tests/data/*"])), "secret")

    def test_a_git_repo(self):
        root = self.repo({".gitignore": "*.log\n", "src/a.py": "a\n", "src/gone.py": "b\n", "foreman/plan.md": "p\n", "foreman/private.md": "p\n",
                          "foreman/dump.sqlite": b"x", "foreman/.env": "K=1\n", "docs/closed/x.md": "x\n",
                          "docs/G.md": "[a](../foreman/plan.md#top) [b](../foreman/.env) [c](../foreman/dump.sqlite) [d](https://x.y) [e](closed/x.md) [f](../../up.md)\n"})
        (root / "src/gone.py").unlink()
        self.put("repo/tests/test_new.py")
        self.put("repo/debug.log")
        self.put("repo/leak.key")
        self.put("up.md")
        m = bf.collect(root, settings(never_upload=["docs/closed/"]))
        self.assertEqual(set(m.files), {".gitignore", "src/a.py", "docs/G.md", "foreman/plan.md", "tests/test_new.py"})
        self.assertEqual(m.left_out["docs/closed/x.md"], "never_upload")      # a docs link never beats never_upload
        self.assertEqual(m.left_out["leak.key"], "secret")
        self.assertNotIn("debug.log", m.left_out)
        self.assertNotIn("tests/test_new.py", m.tracked)

    def test_a_subfolder_sends_its_repo_and_an_ignored_folder_only_itself(self):
        root = self.repo({".gitignore": "scratch/\n", "backend/tests/test_a.py": "a\n", "top.py": "t\n"})
        self.assertEqual(bf.find_root(root / "backend"), (root, True))
        self.put("repo/scratch/fx/test_f.py")
        m = bf.collect(root / "scratch/fx", settings())
        self.assertEqual((m.is_git, set(m.files)), (False, {"test_f.py"}))

    def test_a_folder_outside_git_must_be_small(self):
        for i in range(bf.MAX_PLAIN_FILES + 1):
            self.put(f"home/f{i}.txt")
        with self.assertRaisesRegex(bf.BurstError, "isn't a git repo"):
            bf.collect(self.d / "home", settings())

    def test_links_that_lead_out_or_to_a_secret_stay(self):
        root = self.repo({"ok.txt": "x\n", ".gitignore": ".env\n"})
        self.put("outside.txt")
        self.put("repo/.env")
        try:
            os.symlink(self.d / "outside.txt", root / "out.txt")
            os.symlink(root / ".env", root / "in.txt")
            os.symlink(root / "ok.txt", root / "fine.txt")
        except OSError:
            self.skipTest("no right to make links here")
        m = bf.collect(root, settings())
        self.assertEqual(set(m.files), {"ok.txt", "fine.txt", ".gitignore"})
        self.assertFalse(bf.link_target_ok(root, root / "out.txt", settings()))

    def test_a_linked_folder_never_brings_in_what_it_points_at(self):
        root = self.repo({"ok.txt": "x\n", "private/a.txt": "x\n"})
        self.put("elsewhere/diary.txt")
        for name, target in (("out", self.d / "elsewhere"), ("in", root / "private")):
            if os.name == "nt":                                                # a junction needs no special right on Windows
                subprocess.run(["cmd", "/c", "mklink", "/J", str(root / name), str(target)], check=True, capture_output=True)
            else:
                os.symlink(target, root / name, target_is_directory=True)
        for folder in (root, self.d / "plain"):
            if folder != root:                                                 # the same for a folder outside git
                folder.mkdir()
                (root / "out").rename(folder / "out")
            m = bf.collect(folder, settings(never_upload=["private/"]))
            self.assertEqual([f for f in m.files if f != "ok.txt"], [], folder)
            with self.assertRaisesRegex(RuntimeError, "leads outside"):        # and the last check stops it too
                bf.pack(m, ["out/diary.txt"], settings(), {})

    def test_the_run_bit_and_linux_line_endings_go_along(self):
        root = self.repo({"run.sh": "#!/bin/sh\necho hi\n", "dos.bat": b"a\r\n", ".gitattributes": "*.bat -text\n"})
        self.git("update-index", "--chmod=+x", "run.sh", root=root)
        before = bf.digests(bf.collect(root, settings()))
        self.git("config", "core.autocrlf", "true", root=root)
        (root / "run.sh").write_bytes(b"#!/bin/sh\r\necho hi\r\n")             # what a Windows checkout holds
        m = bf.collect(root, settings())
        self.assertEqual(m.content("run.sh"), b"#!/bin/sh\necho hi\n")
        self.assertEqual(m.content("dos.bat"), b"a\r\n")                       # stored with CRLF on purpose
        self.assertEqual(bf.digests(m)["run.sh"], before["run.sh"])
        self.assertTrue(before["run.sh"].endswith("x"))
        with tarfile.open(fileobj=io.BytesIO(bf.pack(m, m.files, settings(), {"a.json": b"1"}))) as tf:
            self.assertEqual(tf.getmember("run.sh").mode, 0o755)
            self.assertEqual(tf.extractfile(".burst/a.json").read(), b"1")

    def test_text_shaped_like_a_key_is_named_before_the_yes(self):
        # built at run time from hashes, so no scanner reads this file as holding keys
        rnd = lambda s: hashlib.sha256(s.encode()).hexdigest()                 # noqa: E731
        keys = {"src/a.py": "ROUTER = '" + "sk-or-v1-" + rnd("a") + "'\n", "tests/k.txt": "AKIA" + rnd("b")[:16].upper() + "\n",
                "tests/fx.pem.txt": "-----BEGIN " + "RSA PRIVATE KEY-----\n" + base64.b64encode(bytes.fromhex(rnd("c") * 2)).decode() + "\n"}
        quiet = {"src/b.py": "KEY = 'sk-or-v1-" + string.ascii_lowercase + string.digits + "'\n", "src/c.py": "x = 1\n",
                 "tests/d.py": "K = 'sk-or-v1-" + "0" * 64 + "'\nT = 'sk-proj-" + "CANARY-never-sent-" * 6 + "'\n",
                 "src/scan.mjs": "const PEM = /-----BEGIN " + "[A-Z ]*PRIVATE KEY-----/;\n"}
        m = bf.collect(self.repo({**keys, **quiet}), settings())
        self.assertEqual(bf.key_shaped(m), sorted(keys))

    def test_pack_checks_every_path_again(self):
        root = self.repo({"a.py": "a\n", "db.sqlite": b"x"})
        m = bf.collect(root, settings())
        self.assertNotIn("db.sqlite", m.files)
        with self.assertRaisesRegex(RuntimeError, "refusing to send db.sqlite"):
            bf.pack(m, ["db.sqlite"], settings(), {})

    def test_a_file_a_test_names_goes_though_its_folder_is_skipped_and_only_that_file(self):
        test = ("import os\nfrom pathlib import Path\nROOT = Path(__file__).resolve().parents[1]\n\ndef test_reads():\n"
                "    for name in ('index.html', 'card.css'):\n        assert (ROOT / f'foreman/designs/page/{name}').read_text()\n"
                "    assert (ROOT / 'foreman' / 'designs' / 'joined.svg').is_file()\n    assert Path('foreman/designs/' + 'added.txt').is_file()\n"
                "    assert os.path.exists(os.path.join(ROOT, 'foreman', 'designs', 'os-joined.js'))\n    assert Path('scratch/whole.txt').is_file()\n")
        beside = "from pathlib import Path\n\ndef test_reads():\n    assert (Path(__file__).parent / '../../foreman/designs/beside.md').is_file()\n"
        named = {"foreman/designs/page/index.html", "foreman/designs/page/card.css", "foreman/designs/joined.svg", "foreman/designs/added.txt",
                 "foreman/designs/os-joined.js", "foreman/designs/beside.md", "scratch/whole.txt"}
        others = {"foreman/designs/page/unnamed.css", "foreman/designs/other/big.html", "scratch/unnamed.txt", "foreman/jobs/a.md"}
        root = self.repo({**{f: "x\n" for f in named | others}, "tests/test_design.py": test, "tests/unit/test_beside.py": beside, "conftest.py": "P = 'foreman/jobs/a.md'\n"})
        m = bf.collect(root, settings())
        self.assertEqual(set(m.named), named | {"foreman/jobs/a.md"})          # a conftest.py counts as a test file
        self.assertLessEqual(named, set(m.files))
        self.assertEqual({m.left_out.get(f) for f in others - {"foreman/jobs/a.md"}}, {"skip"})     # never the folder around a named file
        with tarfile.open(fileobj=io.BytesIO(bf.pack(m, m.files, settings(), {})), mode="r:gz") as tf:
            self.assertLessEqual(named, set(tf.getnames()))
        with self.assertRaisesRegex(RuntimeError, "refusing to send scratch/unnamed.txt: skip"):
            bf.pack(m, ["scratch/unnamed.txt"], settings(), {})

    def test_a_test_never_brings_a_secret_local_data_or_what_the_owner_keeps_home(self):
        stays = {".env": "secret", "foreman/.env": "secret", "foreman/server.pem": "secret", "foreman/auth.json": "secret", "foreman/prod.env": "secret",
                 "foreman/.secrets/t.txt": "secret", "foreman/dump.sqlite": "local data", "foreman/clip.mp4": "local data",
                 "foreman/__pycache__/x.pyc": "cache", "foreman/closed/x.md": "never_upload", "private/x.md": "never_upload"}
        test = f"NAMES = {[*stays, 'foreman/ok.md']!r}\nP = ROOT / 'foreman' / '.env'\nQ = f'foreman/{{NAME}}'\nNAME = 'server.pem'\n"
        root = self.repo({**{f: "K=1\n" for f in stays}, "foreman/ok.md": "x\n", "tests/test_names.py": test})
        s = settings(never_upload=["foreman/closed/", "private/"])
        m = bf.collect(root, s)
        self.assertEqual(set(m.named), {"foreman/ok.md"})
        self.assertEqual({f: m.left_out.get(f) for f in stays}, stays)
        self.assertEqual(set(m.files), {"foreman/ok.md", "tests/test_names.py"})
        for f in stays:
            with self.assertRaisesRegex(RuntimeError, f"refusing to send {f}"):
                bf.pack(m, [f], s, {})

    def test_only_test_files_that_are_sent_name_files_and_a_run_time_name_is_not_guessed(self):
        listing = ("import os\nfrom names import NAME\n\ndef test_all():\n    for name in os.listdir('foreman/designs'):\n"
                   "        open(f'foreman/designs/{name}').close()\n    open('foreman/designs/' + NAME).close()\n"
                   "    assert 'see [the page](foreman/designs/c.html) for more'\n")
        root = self.repo({**{f"foreman/designs/{n}.html": "x\n" for n in "abcde"}, "src/app.py": "P = 'foreman/designs/a.html'\n",
                          "tests/names.py": "NAME = 'b.html'\n", "tests/test_listing.py": listing,
                          "tests/test_broken.py": "P = 'foreman/designs/d.html'\ndef broken(:\n",
                          "foreman/tests/test_record.py": "P = 'foreman/designs/e.html'\n"})
        m = bf.collect(root, settings())
        self.assertEqual((set(m.named), [f for f in m.files if f.startswith("foreman/")]), (set(), []))
        m = bf.collect(root, settings(skip=["foreman/d*"]))                    # now foreman/tests/ is sent, so its test names a file
        self.assertEqual(set(m.named), {"foreman/designs/e.html"})
        self.put("repo/tests/test_more.py", "P = 'foreman/designs/a.html'\n")       # a test file git doesn't hold yet counts too
        self.assertEqual(set(bf.collect(root, settings(skip=["foreman/d*"])).named), {"foreman/designs/a.html", "foreman/designs/e.html"})

    def test_settings_are_strict(self):
        for bad in ({"machinez": 2}, {"machines": 0}, {"machines": "25"}, {"skip": "foreman/"}, {"env": {"MY_API_KEY": "x"}}, {"env": {"A B": "x"}},
                    {"project": "My Shop"}, {"install": ["a\nb"]}, {"keep_local_env": ["x;y"]}, {"slow_paths": ["../other"]},
                    {"slow_paths": ["/abs/tests"]}, {"slow_paths": ["C:/x"]}, {"slow_paths": ["tests\\..\\.."]}, {"slow_paths": "tests/"}):
            with self.assertRaises(bf.BurstError, msg=str(bad)):
                settings(**bad)
        with self.assertRaisesRegex(bf.BurstError, "hasn't agreed"):
            bf.require_yes(settings(owner_yes=" "))


# ---- where a run goes -----------------------------------------------------------------------------------------------

class Route(Tmp):
    def setUp(self):
        super().setUp()
        self.root = self.repo({f"tests/test_{i}.py": "x\n" for i in range(6)})
        self.s = settings(keep_local_markers=["postgres", "redis"], keep_local_env=["TEST_DB_URL"])

    def why(self, *args, adapter="", **env):
        return bp.stays_local(args, self.s, self.root, env, adapter)

    def test_a_run_that_can_select_service_tests_stays(self):
        self.put("repo/tests/test_db.py", "import pytest\n@pytest.mark.postgres\ndef test_q(): pass\n")
        self.assertIn("postgres tests", self.why("tests"))
        self.assertIn("postgres tests", self.why("tests", FOREMAN_BURST_FORCE="1"))
        self.assertIn("postgres tests", self.why("-m", "not slow", "tests"))
        for args in (["-m", "not postgres", "tests"], ["-m", "not postgres and not redis", "tests"]):
            self.assertEqual(self.why(*args), "", args)
        self.put("repo/conftest.py", "def pytest_collection_modifyitems(items):\n    for i in items:\n        i.add_marker('redis')\n")
        self.assertIn("redis tests", self.why("-m", "not postgres", "tests"))
        for name, text in (("pytest.ini", '[pytest]\naddopts = -ra\n    -m "not postgres and not redis"\n'),
                           ("pyproject.toml", "[tool.pytest.ini_options]\naddopts = \"-m 'not postgres and not redis'\"\n"),
                           ("pyproject.toml", '[tool.pytest.ini_options]\naddopts = [\n  "-m",\n  "not postgres and not redis",\n]\n'),
                           ("setup.cfg", "[tool:pytest]\naddopts = -m 'not postgres and not redis'\n")):
            ini = self.put(f"repo/{name}", text)
            self.assertEqual(self.why("tests"), "", name)                  # the ini leaves them out
            self.assertIn("postgres tests", self.why("-m", "slow", "tests"))   # a later -m wins over the ini's
            ini.unlink()

    def test_the_conftest_files_a_run_loads_count_and_the_records_dont(self):
        for i in range(5):
            self.put(f"repo/tests/unit/test_{i}.py")
        self.assertEqual(self.why("tests/unit"), "")
        self.put("repo/tests/conftest.py", "import pytest\npytestmark = pytest.mark.redis\n")
        self.assertIn("redis tests", self.why("tests/unit"))                  # between the run's folder and its tests
        self.put("repo/foreman/burst/test_burst.py", 'keep_local_markers=["postgres"]\n')
        self.assertEqual(self.why("-m", "not redis", "."), "")                 # foreman/ isn't sent, so it isn't read
        self.put("repo/lib/test_x.py", 'keep_local_markers=["postgres"]\n')
        self.assertIn("postgres tests", self.why("-m", "not redis", "."))
        self.put("repo/sub/pytest.ini", "[pytest]\n")
        for i in range(4):
            self.put(f"repo/sub/t/test_{i}.py")
        self.assertEqual(self.why("-m", "not redis", "sub/t"), "")             # pytest reads sub/pytest.ini there: tests/ isn't loaded

    def test_a_flag_of_the_adapters_own_must_go_along(self):
        own = '_burst_here () \n{ \n    no_paid python -m pytest -rfE -q ${W:+-n "$W" --dist loadfile} -m "not load" -p no:randomly "$@" > "$o" 2>&1;\n}'
        self.assertEqual([w for _, _, w in bp.adapter_flags(own)], [["-m", "not load"], ["-p", "no:randomly"]])
        self.assertIn("-m 'not load', -p no:randomly", self.why("tests", adapter=own))
        self.assertIn("-p no:randomly", self.why("tests", adapter=own, FOREMAN_BURST_FORCE="1"))
        self.s = settings(pytest_args=["-m", "not load", "-p", "no:randomly"])
        self.assertEqual(self.why("tests", adapter=own), "")
        for plain in ("", "_burst_here () { no_paid python -m pytest -rfE --durations=30 \"$@\" > \"$o\"; }", "_burst_here () { npx jest \"$@\"; }"):
            self.assertEqual(bp.adapter_flags(plain), [], plain)

    def test_big_runs_go(self):
        for args in ([], ["tests"], ["."], ["-m", "not postgres", "tests/"], ["-m=not postgres and not slow", "tests"], ["-m(not postgres)", "tests"],
                     ["-q", "-x", "--tb", "short", "tests"], [f"tests/test_{i}.py" for i in range(4)], [str(self.root / "tests")]):
            self.assertEqual(self.why(*args), "", args)

    def test_small_runs_stay_unless_forced(self):
        for args in (["tests/test_1.py"], ["tests/test_1.py", "tests/test_2.py", "tests/test_3.py"], ["-k", "thing", "tests"],
                     ["tests/test_1.py::a", "tests/test_1.py::b", "tests/test_1.py::c", "tests/test_1.py::d"]):
            self.assertTrue(self.why(*args), args)
            self.assertEqual(self.why(*args, FOREMAN_BURST_FORCE="1"), "", args)

    def test_slow_paths_send_even_one_file_and_spread_it_over_every_machine(self):
        self.put("repo/tests/slow/test_harness.py", "x\n")
        self.put("repo/tests/slow/test_exam.py", "x\n")
        self.s = settings(keep_local_markers=["postgres"], slow_paths=["tests/slow/", "tests/test_1.py"], machines=7)
        for args in (["tests/slow/test_harness.py"], ["tests/slow"], ["tests/test_1.py", "tests/slow/test_exam.py"], ["-q", "tests/slow/test_exam.py"]):
            self.assertEqual(self.why(*args), "", args)
            targets = bp.parse(args)[1]
            self.assertEqual(bp.machines_for(self.root, targets, self.s, bp.count_files(self.root, targets, self.s, 7)), 7, args)
        for args in (["tests/slow/test_harness.py::test_one"], ["-k", "one", "tests/slow"], ["tests/slow/test_harness.py", "tests/test_2.py"],
                     ["tests/test_2.py"], ["--cov=shop", "tests/slow"], ["--lf", "tests/slow"]):
            self.assertTrue(self.why(*args), args)                         # a single test, a pick, a file not listed, coverage
        self.s = settings(keep_local_markers=["postgres"], keep_local_env=["TEST_DB_URL"], slow_paths=["tests/slow"])
        self.assertIn("TEST_DB_URL", self.why("tests/slow", TEST_DB_URL="postgresql://x"))
        self.put("repo/tests/slow/test_db.py", "import pytest\n@pytest.mark.postgres\ndef test_q(): pass\n")
        self.assertIn("postgres tests", self.why("tests/slow"))            # a service test in a slow folder still stays
        targets = ["tests/test_1.py", "tests/test_2.py"]
        self.assertEqual(bp.machines_for(self.root, targets, self.s, 2), 2)   # an ordinary run: no more machines than files

    def test_services_coverage_and_local_files_stay_even_when_forced(self):
        for args in (["-m", "postgres", "tests"], ["-mpostgres", "tests"], ["-m", "postgres or slow", "tests"], ["-m", "not postgres or redis", "tests"],
                     ["-m", "not (postgres and slow)", "tests"], ["-m", "not postgres and redis", "tests"], ["-k", "postgres", "tests"], ["--cov=shop", "tests"], ["--cov", "shop", "tests"],
                     ["--lf", "tests"], ["--junitxml=o.xml", "tests"], ["-n0", "tests"], ["-p", "no:xdist", "tests"], ["--pdb", "tests"], ["-c", "x.ini", "tests"],
                     ["nowhere"], [str(self.d)], ["../../x"]):
            self.assertTrue(self.why(*args, FOREMAN_BURST_FORCE="1"), args)
        self.assertIn("TEST_DB_URL", self.why("tests", TEST_DB_URL="postgresql://x", FOREMAN_BURST_FORCE="1"))
        self.assertTrue(self.why("tests", PYTEST_ADDOPTS="-x", FOREMAN_BURST_FORCE="1"))

    def test_the_command_sets_the_workers_itself(self):
        p = bc.Payload(True, b"", 0, 0, False, "backend", True)
        flags, targets = bp.parse(["-n", "auto", "--dist=loadfile", "-m", "not slow", "-rA", "tests/a b.py"])
        cmd = bp.pytest_command(p, settings(workers=3, packages=["shop"], pythonpath=["src"], strip_env=["MY_KEY"]), 2, 5, flags, targets, True)
        self.assertNotIn("auto", cmd)
        self.assertNotIn("loadfile", cmd)
        for part in ("-n 3 ", "--splits 5 --group 2", "-m 'not slow' -rA 'tests/a b.py'", "cd /work/backend", "PYTHONPATH=/work/.burst:/work/src", "MY_KEY", "DAYTONA_API_KEY", "/work shop"):
            self.assertIn(part, cmd)


# ---- one answer from many machines ----------------------------------------------------------------------------------

def part(n, code, times, total=3, text=None, **kw):
    counts = f"{len(times)} passed" if code == 0 else "1 failed, 1 passed" if code == 1 else "no tests ran"
    return bp.Part(n, code, text or f"=== {counts}, 1 warning in 0.50s ===", {"list": "h", "total": total, "selected": len(times), "times": {t: 0.1 for t in times}, **kw})


class Report(unittest.TestCase):
    def test_the_output_ends_like_pytests_own(self):
        parts = [part(1, 1, ["a", "b"]), part(2, 0, ["c"]), part(3, 5, [])]
        bp.check_whole(parts, False)
        code = bp.exit_code(parts)
        out = bp.report(parts, code, 12.5, 30, "[burst] head")
        self.assertEqual(code, 1)
        self.assertTrue(out.endswith("===== 1 failed, 2 passed in 12.50s =====\n"), out)
        self.assertNotIn("no tests ran", out)                                  # ran_ok would call the whole run empty

    def test_quiet_output_counts_too(self):
        quiet = [part(1, 1, ["a", "b"], text="F.\n1 failed, 1 passed in 0.50s"), part(2, 0, ["c"], text=".\n1 passed in 0.20s")]
        self.assertTrue(bp.report(quiet, 1, 3, 9, "h").endswith("===== 1 failed, 2 passed in 3.00s =====\n"))
        told = [part(1, 1, ["a", "b"], text="", counts={"failed": 1, "passed": 1, "error": 1, "skipped": 0})]
        self.assertTrue(bp.report(told, 1, 3, 9, "h").endswith("===== 1 failed, 1 passed, 1 error in 3.00s =====\n"))

    def test_an_empty_run_stays_empty(self):
        parts = [part(1, 5, [], total=0)]
        bp.check_whole(parts, False)
        self.assertEqual(bp.exit_code(parts), 5)
        self.assertIn("no tests ran", bp.report(parts, 5, 1, 1, "h").splitlines()[-1])

    def test_a_missing_file_that_skip_kept_here_is_named(self):
        text = ("E   FileNotFoundError: [Errno 2] No such file or directory: '/work/foreman/designs/index.html'\n"
                "E   FileNotFoundError: [Errno 2] No such file or directory: '/tmp/work_run/scratch/gate.txt'\n"
                "E   FileNotFoundError: [Errno 2] No such file or directory: 'foreman/relative.css'\n"
                "E   FileNotFoundError: [Errno 2] No such file or directory: '/work/src/missing.py'\n"
                "E   FileNotFoundError: [Errno 2] No such file or directory: '/tmp/pytest-of-root/pytest-0/t0/scratch/x.json'\n"
                "E   FileNotFoundError: [Errno 2] No such file or directory: '/work/foreman/.env'\n=== 1 failed, 1 passed in 0.50s ===")
        parts = [part(1, 1, ["a", "b"], text=text)]
        left = bp.left_here(parts, settings())
        self.assertEqual(left, ["foreman/designs/index.html", "foreman/relative.css", "scratch/gate.txt"])
        self.assertEqual(bp.left_here([part(1, 1, ["a"], text="No such file or directory: 'jobs/a.md'")], settings(), "foreman"), ["foreman/jobs/a.md"])
        out = bp.report(parts, 1, 3, 9, "h", left)
        self.assertIn('"skip" keeps on this machine, so the error happens only in the cloud', out)
        self.assertTrue(out.endswith("===== 1 failed, 1 passed in 3.00s =====\n"), out)       # pytest's closing line stays last
        self.assertNotIn("only in the cloud", bp.report(parts, 1, 3, 9, "h"))

    def test_a_test_no_machine_ran_is_never_a_pass(self):
        for parts in ([part(1, 0, ["a"]), part(2, 0, ["c"])], [part(1, 0, ["a", "b"]), part(2, 0, ["b"])],
                      [part(1, 0, ["a", "b"]), part(2, 0, ["c"], list="other")], [bp.Part(1, 0, "", {})]):
            with self.assertRaises(bf.BurstError):
                bp.check_whole(parts, False)
        bp.check_whole([part(1, 1, ["a"], selected=3)], True)                  # -x stops early by design


# ---- the stand-in for Daytona ---------------------------------------------------------------------------------------

class NotFoundError(Exception):
    pass


class FakeBox:
    def __init__(self, cloud, n, params):
        self.id, self.cloud, self.params, self.files = f"box{n}", cloud, params, {}
        self.fs = types.SimpleNamespace(upload_file=self.upload, download_file=self.download)
        self.process = types.SimpleNamespace(exec=self.exec)

    async def upload(self, data, path, timeout=0):
        self.files[path] = data

    async def download(self, path):
        if self.cloud.meta is None:
            raise ConnectionError("cut off")
        return json.dumps(self.cloud.meta).encode()

    async def exec(self, cmd, cwd=None, timeout=None):
        self.cloud.commands.append(cmd)
        return types.SimpleNamespace(**dict(zip(("exit_code", "result"), await self.cloud.answer(self, cmd))))


class FakeCloud:
    """The calls Burst makes, with machines that answer from a function."""

    def __init__(self, meta, tests=("a", "b", "c", "d")):
        self.meta, self.tests, self.commands, self.made, self.deleted = meta, tests, [], [], []
        self.ids = itertools.count(1)
        self.fail_create = self.fail_delete = self.made_then_failed = 0
        self.slow_create = 0.0
        self.hang = False
        self.state = "ACTIVE"
        self.v0 = self
        self.snapshot = types.SimpleNamespace(get=self.get, activate=self.activate)

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return None

    async def get(self, name):
        if self.state is None:
            raise NotFoundError(name)
        return types.SimpleNamespace(id="snap1", name=name, state=f"SnapshotState.{self.state}")

    async def activate(self, _):
        self.state = "ACTIVE"

    async def create(self, params, timeout=0):
        if self.fail_create:
            self.fail_create -= 1
            raise RuntimeError("no room on the account")
        box = FakeBox(self, next(self.ids), params)
        await asyncio.sleep(self.slow_create)
        self.made.append(box)
        if self.made_then_failed:                       # as the client does when a start times out: the machine is there
            self.made_then_failed -= 1
            raise TimeoutError(f"Sandbox {box.id} was created before the timeout and may still be starting.")
        return box

    async def list(self, query):
        for box in list(self.made):
            if box.id not in self.deleted and all(box.params.labels.get(k) == v for k, v in query.labels.items()):
                yield box

    async def delete(self, box):
        if self.fail_delete:
            self.fail_delete -= 1
            raise ConnectionError("try again")
        self.deleted.append(box.id)

    async def answer(self, box, cmd):
        if "-m pytest" not in cmd:
            return 0, ""
        if self.hang:
            await asyncio.sleep(60)
        parts, me = (int(cmd.split("--splits ")[1].split()[0]), int(cmd.split("--group ")[1].split()[0])) if "--splits" in cmd else (1, 1)
        mine = self.tests[me - 1::parts]
        ran = {"list": "h", "total": len(self.tests), "selected": len(mine), "times": {t: 0.1 for t in mine}}
        return (0 if mine else 5), f"=== {len(mine)} passed in 0.10s ===\nBURST-RAN {json.dumps(ran)}" if mine else f"=== no tests ran in 0.10s ===\nBURST-RAN {json.dumps(ran)}"


def fake_sdk():
    v0 = types.ModuleType("daytona.v0")
    v0.CreateSandboxFromSnapshotParams = v0.ListSandboxesQuery = lambda **kw: types.SimpleNamespace(**kw)
    return mock.patch.dict(sys.modules, {"daytona": types.ModuleType("daytona"), "daytona.v0": v0})


class CloudCase(Tmp):
    """A repo, its snapshot and the stand-in, with no tests of its own."""

    def setUp(self):
        super().setUp()
        self.s = settings(machines=3)
        self.root = self.repo({f"tests/test_{i}.py": "x\n" for i in range(6)})
        m = bf.collect(self.root, self.s)
        self.cloud = FakeCloud({"keys": bf.snapshot_keys(self.root, self.s), "seed": bf.digests(m)})
        (self.d / "burst.json").write_text(json.dumps({"project": "shop", "owner_yes": "yes", "packages": ["-"], "machines": 3}))
        for patch in (fake_sdk(), mock.patch.object(bp, "client", lambda: self.cloud), mock.patch.object(bb, "client", lambda: self.cloud)):
            patch.start()
            self.addCleanup(patch.stop)

    def run_it(self, *args, timeout=30):
        out, ex = self.d / "o.txt", self.d / "o.exit"
        for f in (out, ex):
            f.unlink(missing_ok=True) if f.exists() else None
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            rc = bp.main(["--cwd", str(self.root), "--state", str(self.d), "--settings", str(self.d / "burst.json"), "--timeout", str(timeout),
                          "--out", str(out), "--exit-file", str(ex), "--", *(args or ["tests"])])
        self.err = err.getvalue()
        return rc, (out.read_text() if out.exists() else None), (ex.read_text().strip() if ex.exists() else None)

    def nothing_left(self):
        self.assertEqual(sorted(b.id for b in self.cloud.made), sorted(set(self.cloud.deleted)))


class Cloud(CloudCase):
    def test_a_whole_run(self):
        rc, out, ex = self.run_it()
        self.assertEqual((rc, ex), (0, "0"), self.err)
        self.assertIn("4 passed in", out.splitlines()[-1])
        self.assertIn("BURST SUMMARY: 3 machines", out)
        self.assertEqual(len(json.loads((self.d / ".burst-times.json").read_text())), 4)
        box = self.cloud.made[-1].params
        self.assertTrue(box.ephemeral and box.ttl_minutes and box.auto_stop_interval == box.ttl_minutes and box.target == "eu")
        self.nothing_left()

    def test_only_what_changed_is_sent(self):
        meta = self.cloud.meta
        self.put("repo/tests/test_1.py", "changed\n")
        self.put("repo/tests/test_9.py", "new\n")
        (self.root / "tests/test_0.py").unlink()
        p = bc.payload_for(self.root, self.s, meta)
        with tarfile.open(fileobj=io.BytesIO(p.data)) as tf:
            self.assertEqual({n for n in tf.getnames() if not n.startswith(".burst/")}, {"tests/test_1.py", "tests/test_9.py"})
            self.assertEqual(json.load(tf.extractfile(".burst/deleted.json")), ["tests/test_0.py"])
        self.assertEqual((p.over, p.workdir), (True, "/work"))
        with mock.patch.object(bc, "MAX_CHANGED", 1):                          # too much to lay over: everything, in a fresh folder
            p = bc.payload_for(self.root, self.s, meta)
        self.assertEqual((p.over, p.workdir, p.sent), (False, "/tmp/work_run", 6))
        self.assertIn("rm -rf /tmp/work_run && mkdir", bc.unpack_command(p))

    def test_a_changed_requirement_reinstalls_and_a_changed_image_stops(self):
        self.cloud.meta["keys"]["deps"] = "old"
        self.s = settings(install=["pip install -r r.txt"])
        self.assertTrue(bc.payload_for(self.root, self.s, self.cloud.meta).reinstall)
        self.cloud.meta["keys"]["image"] = "old"
        with self.assertRaisesRegex(bf.BurstError, "build --replace"):
            bc.payload_for(self.root, self.s, self.cloud.meta)

    def test_a_machine_that_does_not_start_is_tried_once_more(self):
        self.run_it()                                                          # fills the cache, so the next failure is a test machine's
        self.cloud.fail_create = 1
        self.assertEqual(self.run_it()[0], 0, self.err)
        self.cloud.fail_create = 99
        rc, out, _ = self.run_it()
        self.assertEqual((rc, out), (75, None))
        self.assertIn("NO ANSWER: machine", self.err)
        self.assertIn("no room on the account", self.err)
        self.nothing_left()

    def test_a_half_answer_is_no_answer(self):
        for code, text in ((137, "Killed"), (2, "ERROR collecting x"), (4, "usage: pytest"), (97, "package shop loads from /usr/lib"), (0, "=== 4 passed in 1s ===")):
            async def answer(box, cmd, code=code, text=text):
                return (code, text) if "-m pytest" in cmd else (0, "")
            with mock.patch.object(self.cloud, "answer", answer):
                rc, out, ex = self.run_it()
            self.assertEqual((rc, out, ex), (75, None, None), text)
        self.nothing_left()

    def test_the_hang_guard_and_a_signal_delete_every_machine(self):
        self.cloud.hang = True
        rc, out, ex = self.run_it(timeout=1)
        self.assertEqual((rc, ex), (0, "124"))
        self.nothing_left()
        before = signal.getsignal(signal.SIGINT)

        async def answer(box, cmd):
            if "-m pytest" in cmd:
                signal.raise_signal(signal.SIGINT)
                await asyncio.sleep(60)
            return 0, ""
        with mock.patch.object(self.cloud, "answer", answer):
            rc, out, ex = self.run_it()
        self.assertEqual((rc, ex), (0, "130"))
        self.assertIs(signal.getsignal(signal.SIGINT), before)
        self.nothing_left()

    def test_a_machine_still_being_made_when_the_run_stops_is_deleted_too(self):
        self.run_it()
        self.cloud.slow_create = 1.5
        rc, out, ex = self.run_it(timeout=1)
        self.assertEqual((rc, out, ex), (75, None, None))                       # the start took the time: no hang, it runs here
        self.assertIn("starting the machines took", self.err)
        self.assertGreater(len(self.cloud.made), 3)
        self.nothing_left()

    def test_a_start_that_fails_after_making_its_machine_leaves_nothing(self):
        self.run_it()
        self.cloud.made_then_failed = 1
        self.assertEqual(self.run_it()[0], 0, self.err)                        # tried once more, on a new machine
        self.cloud.made_then_failed = 99
        self.assertEqual(self.run_it()[0], 75)
        self.nothing_left()

    def test_a_failed_delete_is_tried_again(self):
        async def go():
            fleet = bc.Fleet(self.cloud, self.s, "r", 60)
            box = await fleet.open("1")
            self.cloud.fail_delete = 1
            await fleet.close(box)
            return fleet.live
        self.assertEqual(asyncio.run(go()), {})
        self.nothing_left()

    def test_what_a_snapshot_holds_is_never_guessed(self):
        meta, self.cloud.meta = self.cloud.meta, None                          # the download fails
        self.assertEqual(self.run_it()[0], 75)
        self.assertFalse((self.d / "cache/snap1.json").exists())               # and is not remembered
        self.cloud.meta = meta
        self.assertEqual(self.run_it()[0], 0, self.err)
        self.assertTrue((self.d / "cache/snap1.json").exists())
        self.nothing_left()

    def test_a_sleeping_snapshot_wakes_and_a_missing_one_says_so(self):
        self.cloud.state = "INACTIVE"
        self.assertEqual(self.run_it()[0], 0, self.err)
        self.cloud.state = None
        self.assertEqual(self.run_it()[0], 75)
        self.assertIn("burst_snapshot.py build", self.err)

    def test_local_runs_and_no_yes_send_nothing(self):
        self.assertEqual(self.run_it("tests/test_1.py"), (76, None, None))
        (self.d / "burst.json").write_text(json.dumps({"project": "shop"}))
        self.assertEqual(self.run_it()[0], 75)
        self.assertEqual(self.cloud.made, [])


# ---- probes ---------------------------------------------------------------------------------------------------------

PROBES = '''PROBES: list[Probe] = [
    Probe(name="P01 guard", guards="g", path="app.py", old=anchor("app.py", "if n < 0:"), new="if False:", expect_in_output="not raised", tests=["test_app"]),
    Probe(name="P02 nobody looks", guards="g", path="app.py", old=anchor("app.py", "# a note"), new="# another", expect_in_output="zzz", tests=["test_app"]),
    Probe(name="P03 broken python", guards="g", path="app.py", old=anchor("app.py", "return n"), new="return (n", expect_in_output="zzz", tests=["test_app"]),
    Probe(name="P04 red before", guards="g", path="app.py", old=anchor("app.py", "return n"), new="return 1", expect_in_output="zzz", tests=["test_red"]),
]'''


class Probes(CloudCase):
    def setUp(self):
        super().setUp()
        self.app = self.d / "app"
        self.put("app/app.py", "def f(n):\n    if n < 0:\n        raise ValueError\n    # a note\n    return n\n")
        self.put("app/test_app.py", "import unittest, app\nclass T(unittest.TestCase):\n    def test_f(self):\n        self.assertEqual(app.f(2), 2)\n        self.assertRaises(ValueError, app.f, -1)\n")
        self.put("app/test_red.py", "import unittest\nclass T(unittest.TestCase):\n    def test_f(self):\n        self.fail('red')\n")
        src = SNIPPET.read_text(encoding="utf-8")
        for old, new in (('TEST_CMD = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=line"]', 'TEST_CMD = [sys.executable, "-m", "unittest", "-v"]'),
                         ('RESULTS = "pytest"', 'RESULTS = "unittest"'), ("PROBES: list[Probe] = []", PROBES)):
            self.assertEqual(src.count(old), 1, old)
            src = src.replace(old, new)
        self.harness = self.put("app/job_probes.py", src)
        self.put("driver.py", bb.DRIVER)

    def drive(self, pid):
        env = {**os.environ, "PROBE_ROOT": str(self.app), "PYTHONDONTWRITEBYTECODE": "1"}
        res = subprocess.run([sys.executable, str(self.d / "driver.py"), str(self.harness), pid], cwd=self.app, env=env, capture_output=True, text=True, timeout=120)
        return json.loads([ln for ln in res.stdout.splitlines() if ln.startswith(bb.MARK)][-1][len(bb.MARK):])

    def test_the_machine_side_keeps_the_harness_verdicts(self):
        before = (self.app / "app.py").read_bytes()
        for pid, word in (("P01", "BITES"), ("P02", "GREEN"), ("P03", "UNRUN"), ("P04", "UNRUN")):
            self.assertTrue(self.drive(pid).startswith(word), (pid, self.drive(pid)))
        self.assertEqual((self.app / "app.py").read_bytes(), before)

    def probes(self, *ids, lines=None):
        said = dict(lines or {})

        async def answer(box, cmd):
            if "driver.py" not in cmd:
                return 0, ""
            pid = cmd.split()[-2]
            return 0, bb.MARK + json.dumps(said[pid]) if pid in said else "boom"
        out = io.StringIO()
        with mock.patch.object(self.cloud, "answer", answer), contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            rc = bb.main([str(self.harness), *ids, "--cwd", str(self.app), "--settings", str(self.d / "burst.json")])
        return rc, out.getvalue()

    def test_only_all_bites_is_a_pass(self):
        self.assertEqual(self.probes("P01", "P02", lines={"P01": "BITES    P01", "P02": "BITES    P02"})[0], 0)
        rc, out = self.probes("P01", "P02", lines={"P01": "BITES    P01", "P02": "GREEN    P02"})
        self.assertEqual(rc, 1)
        self.assertIn("1/2 bite", out)
        self.assertIn("UNRUN", self.probes("P01")[1])                          # no answer line
        self.assertTrue(any("cp -a" in c or "rm -rf /tmp/probe_copy" in c for c in self.cloud.commands))
        self.nothing_left()

    def test_a_cloud_that_fails_is_never_a_failed_probe(self):
        err = io.StringIO()
        for how in ({"fail_create": 99}, {"snapshot": None}):                  # no room, then a bug
            with mock.patch.multiple(self.cloud, **how), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
                self.assertEqual(bb.main([str(self.harness), "P01", "--cwd", str(self.app), "--settings", str(self.d / "burst.json")]), 75)
        self.assertEqual(err.getvalue().count("NO ANSWER: "), 2)

    def test_out_of_time_is_no_answer_and_the_time_grows_with_the_queue(self):
        async def answer(box, cmd):
            if "driver.py" in cmd:
                await asyncio.sleep(30)
            return 0, ""
        err, seen = io.StringIO(), []
        real = asyncio.wait_for

        def wait_for(aw, timeout):
            seen.append(timeout)
            return real(aw, timeout)
        with mock.patch.object(self.cloud, "answer", answer), mock.patch.object(bb, "SETUP_S", 0), mock.patch.object(bb.asyncio, "wait_for", wait_for), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            rc = bb.main([str(self.harness), "P01", "P02", "P03", "P04", "--timeout", "1", "--cwd", str(self.app), "--settings", str(self.d / "burst.json")])
        self.assertEqual(rc, 75)                                               # the harness then runs here
        self.assertIn("NO ANSWER: the probes took more than 2s", err.getvalue())
        self.assertEqual(seen[0], 2)                                           # 4 probes on 3 machines: two rounds
        self.nothing_left()

    def test_a_rotten_anchor_never_costs_a_machine(self):
        self.put("app/app.py", "def f(n):\n    if n < 0:\n        raise ValueError\n    # a note\n    return n\n")
        src = self.harness.read_text(encoding="utf-8").replace('old=anchor("app.py", "if n < 0:")', 'old="gone"')
        self.harness.write_text(src, encoding="utf-8")
        self.assertEqual(self.probes("P01")[0], 1)
        self.assertEqual(self.cloud.made, [])


# ---- setup ----------------------------------------------------------------------------------------------------------

class Setup(Tmp):
    def test_the_first_guess(self):
        root = self.repo({"pyproject.toml": "[project]\nname='x'\n[project.optional-dependencies]\ndev = ['pytest']\n[tool.pytest.ini_options]\n"
                                            "pythonpath = ['lib']\naddopts = '--cov=shop'\nmarkers = [\n  'postgres: needs a database',\n  'slow: slow',\n]\n",
                          "lib/shop/__init__.py": "", "lib/tests/__init__.py": "", "lib/tests/data/orders.sqlite": b"x", "data/live.db": b"x",
                          "foreman/test-adapter.sh": 'failed_ids() { grep -oE "pytest -x"; }\nrun_tests()  { local out=$1 ex=$2; shift 2; no_paid python -m pytest -rfE '
                                                     '-m "not load" ${W:+-n "$W"} "$@" >"$out" 2>&1; echo $? >"$ex"; }\nran_ok() { :; }\n'}, name="My Shop")
        data, check = bs.guess(root, "3.11")
        self.assertEqual((data["project"], data["image"], data["pythonpath"], data["packages"]), ("my-shop", "python:3.11-slim", ["lib"], ["shop"]))
        self.assertEqual((data["pytest_args"], data["keep_local_markers"], data["owner_yes"]), (["--no-cov", "-m", "not load"], ["postgres"], ""))
        self.assertTrue(any(c.startswith("pytest_args: -m 'not load' copied from the adapter") for c in check), check)
        self.assertIn("-e '.[dev]'", data["install"][0])
        self.assertEqual([data[k] for k in ("machines", "workers", "cpu", "memory", "disk")], [5, 2, 2, 2, 4])   # what a new account fits
        said = [c for c in check if c.startswith("allow_data")]
        self.assertTrue(said and "lib/tests/data/orders.sqlite" in said[0] and "live.db" not in said[0], check)
        self.assertTrue(check)
        bf.settings_from(data)

    def test_init_yes_and_files(self):
        root = self.repo({"requirements.txt": "pytest\n", "a.py": "a\n", "secret.pem": "x\n"})
        path = self.d / "burst.json"
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            at = ["--repo", str(root), "--settings", str(path)]
            self.assertEqual(bs.main([*at, "init"]), 0)
            self.assertEqual(bs.main([*at, "init"]), 2)                        # never over an existing one
            self.assertEqual(bs.main([*at, "files"]), 0)
            self.assertEqual(bs.main([*at, "yes", "yes, go"]), 0)
        self.assertIn("secret: secret.pem", out.getvalue())
        self.assertNotIn("shaped like a key", out.getvalue())
        self.assertRegex(bf.load_settings(path).owner_yes, r'^\d{4}-\d\d-\d\d: "yes, go"$')
        with contextlib.redirect_stdout(out), mock.patch.object(bs, "load_api_key", lambda: "k"):
            path.write_text(path.read_text().replace("yes, go", "").replace('\\"', ""))
            data = json.loads(path.read_text())
            data["owner_yes"] = ""
            path.write_text(json.dumps(data))
            self.assertEqual(bs.main([*at, "build"]), 2)                       # no yes, no upload

    def test_the_client_stays_out_of_every_requirement(self):
        self.assertIn("daytona[v0-sdk]==", (HERE / "requirements-burst.txt").read_text())
        for f in HERE.glob("burst_*.py"):
            self.assertNotRegex(f.read_text(encoding="utf-8"), r"(?m)^(import|from) daytona", f.name)


# ---- the test adapter -----------------------------------------------------------------------------------------------

@unittest.skipUnless(BASH, "no bash here")
class Adapter(Tmp):
    """The hook in Bash, with a small script in place of .venv-burst's Python."""

    def setUp(self):
        super().setUp()
        self.root = self.repo({"foreman/test-adapter.sh": 'run_tests() { local o=$1 e=$2; shift 2; echo "here: $*" >"$o"; echo 0 >"$e"; }\n'
                               '. "$(dirname "${BASH_SOURCE[0]:-$0}")/burst/burst-adapter.sh"\n',
                               "foreman/burst/burst-adapter.sh": (HERE / "burst-adapter.sh").read_bytes()})

    def sh(self, body, answer="exit 76", **env):
        py = self.put("py.sh", '#!/usr/bin/env bash\nwhile [ $# -gt 0 ]; do case "$1" in --out) o=$2;; --exit-file) e=$2;; --adapter) a=$2;; esac; shift; done\n'
                      + answer + "\n")
        py.chmod(0o755)
        clean = {k: v for k, v in os.environ.items() if not k.startswith("FOREMAN_")}
        res = subprocess.run([BASH, "-c", f'set -u; cd "$1"; source foreman/test-adapter.sh; {body}', "_", self.root.as_posix()],
                             env={**clean, "FOREMAN_BURST_PY": py.as_posix(), **env}, capture_output=True, text=True, timeout=60)
        return res.stdout.strip(), res.stderr.strip()

    RUN = 'run_tests o.txt o.exit tests "a b"; cat o.txt o.exit'

    def test_off_is_the_adapters_own(self):
        self.assertEqual(self.sh(self.RUN), ("here: tests a b\n0", ""))
        self.put("repo/foreman/.burst", "1\n")
        self.assertEqual(self.sh(self.RUN, FOREMAN_BURST="0"), ("here: tests a b\n0", ""))

    def test_the_switch_file_and_the_clouds_answer(self):
        self.put("repo/foreman/.burst", "1\n")
        self.assertEqual(self.sh(self.RUN, 'echo cloud >"$o"; echo 1 >"$e"'), ("cloud\n1", ""))

    def test_a_run_that_belongs_here_is_quiet_and_a_failed_cloud_says_why(self):
        self.assertEqual(self.sh(self.RUN, FOREMAN_BURST="1"), ("here: tests a b\n0", ""))
        out, err = self.sh(self.RUN, 'echo "[burst] NO ANSWER: no room"; exit 75', FOREMAN_BURST="1")
        self.assertEqual(out, "[burst] ran on this machine: the cloud gave no answer (no room)\nhere: tests a b\n0")
        self.assertIn("no room", err)

    def test_the_adapters_own_run_tests_goes_along_and_a_sent_run_says_why_it_stayed(self):
        out, _ = self.sh(self.RUN, 'echo "$a" | grep -c "here: \\$\\*" >"$o"; echo 0 >"$e"', FOREMAN_BURST="1")
        self.assertEqual(out, "1\n0")
        stays = 'echo "[burst] STAYS HERE: only 1 test file(s)"; exit 76'
        self.assertEqual(self.sh(self.RUN, stays, FOREMAN_BURST="1")[0], "here: tests a b\n0")       # quiet as ever
        self.assertEqual(self.sh(self.RUN, stays, FOREMAN_BURST="1", FOREMAN_BURST_FORCE="1")[0],
                         "[burst] ran on this machine: only 1 test file(s)\nhere: tests a b\n0")

    def test_probes_fall_back_to_the_harness_and_say_why(self):
        self.put("repo/h.py", "import sys\nprint('harness', *sys.argv[1:])\nsys.exit(1)\n")
        run = 'AGENT_PY="$PY"; run_probes o.txt o.exit h.py P01; cat o.txt o.exit'
        py = Path(sys.executable).as_posix()
        self.assertEqual(self.sh(run, PY=py)[0], "harness P01\n1")
        self.assertEqual(self.sh(run, "exit 76", PY=py, FOREMAN_BURST="1")[0], "harness P01\n1")
        self.assertEqual(self.sh(run, 'echo "BITES P01"', PY=py, FOREMAN_BURST="1")[0], "BITES P01\n0")
        self.assertEqual(self.sh(run, 'echo "[burst] NO ANSWER: no room"; exit 75', PY=py, FOREMAN_BURST="1")[0],
                         "[burst] ran on this machine: the cloud gave no answer (no room)\nharness P01\n1")

    def test_sourcing_the_hook_twice_never_wraps_itself(self):
        self.assertEqual(self.sh("source foreman/burst/burst-adapter.sh; " + self.RUN)[0], "here: tests a b\n0")

    def test_a_worktree_uses_the_main_checkouts_switch(self):
        self.put("repo/foreman/.burst", "1\n")
        self.git("worktree", "add", "-q", str(self.d / "wt"), "-b", "job", root=self.root)
        out, _ = self.sh(f'cd "{(self.d / "wt").as_posix()}"; source foreman/test-adapter.sh; {self.RUN}', 'echo cloud >"$o"; echo 0 >"$e"')
        self.assertEqual(out, "cloud\n0")


# ---- the plugin, with the real pytest -------------------------------------------------------------------------------

@unittest.skipUnless(all(importlib.util.find_spec(m) for m in ("pytest", "xdist", "pytest_split")), "pytest, pytest-xdist and pytest-split aren't installed")
class Output(unittest.TestCase):
    def test_a_character_the_output_cant_write_never_stops_a_run(self):
        code = ("import sys; sys.path.insert(0, %r); import burst_files; burst_files.plain_output(); "
                "print('Downloading \\u2501\\u2501 \\u2713'); print('[burst] \\u2501', file=sys.stderr)") % str(HERE)
        env = {**os.environ, "PYTHONIOENCODING": "cp1252"}            # Windows output sent to a file or a pipe
        bare = subprocess.run([sys.executable, "-c", code.replace("burst_files.plain_output(); ", "")], capture_output=True, env=env)
        self.assertNotEqual(bare.returncode, 0)                        # what a snapshot build hit: cp1252 has no U+2501
        done = subprocess.run([sys.executable, "-c", code], capture_output=True, env=env)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("\u2501\u2501 \u2713", done.stdout.decode("utf-8"))
        self.assertIn("\u2501", done.stderr.decode("utf-8"))

    def test_every_entry_point_sets_it_before_it_prints(self):
        for mod, argv in ((bs, ["--help"]), (bp, ["--cwd", ".", "--why", "--", "x"]), (bb, ["no_such_harness.py"])):
            with mock.patch.object(mod, "plain_output") as po, contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                try:
                    mod.main(argv)
                except (SystemExit, Exception):                        # noqa: BLE001  only the first line matters here
                    pass
            po.assert_called_once()


class Plugin(Tmp):
    def part(self, n, parts, *args, workers="2"):
        ran = self.d / f"ran{n}.json"
        env = {**os.environ, "PYTHONPATH": str(HERE), "BURST_RAN": str(ran), "PYTHONHASHSEED": "0", "PYTHONDONTWRITEBYTECODE": "1"}
        split = ["--splits", str(parts), "--group", str(n), "--splitting-algorithm", "least_duration"] if parts > 1 else []
        res = subprocess.run([sys.executable, "-m", "pytest", "-p", "burst_plugin", "-n", workers, "--dist", "worksteal", "-rfE", *split, *args],
                             cwd=self.d / "t", env=env, capture_output=True, text=True, timeout=120)
        return bp.Part(n, res.returncode, res.stdout, json.loads(ran.read_text()))

    def test_parts_add_up_to_the_whole_suite(self):
        for i in range(3):
            self.put(f"t/test_{i}.py", "import pytest\n@pytest.mark.parametrize('n', range(5))\ndef test_p(n):\n    assert n != 3\n@pytest.mark.skip\ndef test_s(): pass\n")
        parts = [self.part(n, 3) for n in (1, 2, 3)]
        bp.check_whole(parts, False)
        self.assertEqual(bp.exit_code(parts), 1)
        self.assertIn("3 failed, 12 passed, 3 skipped in", bp.report(parts, 1, 1, 1, "h").splitlines()[-1])
        with self.assertRaises(bf.BurstError):
            bp.check_whole(parts[:2], False)
        chosen = [self.part(n, 2, "-k", "test_p") for n in (1, 2)]             # a filter is applied before the split
        bp.check_whole(chosen, False)
        self.assertEqual(sum(p.ran["selected"] for p in chosen), 15)
        for quiet in ("-q", "-qq"):                                            # -q drops the closing line's borders, -qq the line
            parts = [self.part(n, 3, quiet) for n in (1, 2, 3)]
            self.assertIn("3 failed, 12 passed, 3 skipped in", bp.report(parts, 1, 1, 1, "h").splitlines()[-1], quiet)

    def test_an_empty_folder_is_an_empty_run(self):
        (self.d / "t").mkdir()
        p = self.part(1, 1)
        bp.check_whole([p], False)
        self.assertEqual(bp.exit_code([p]), 5)


if __name__ == "__main__":
    unittest.main()
