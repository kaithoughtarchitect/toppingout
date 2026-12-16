"""Tests for run_times.py. Stdlib only:  python test_run_times.py"""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_times  # noqa: E402

WHOLE = "tests/a.py ....\n============ 100 passed, 2 failed, 3 skipped in 600.00s (0:10:00) ============\n"
PART = "tests/a.py ..\n=================== 10 passed in 60.50s ===================\n"
UNIT = "......\n----------------------------------------------------------------------\nRan 6 tests in 1.5s\n\nOK\n"
DUR = ("============================ slowest 30 durations =============================\n"
       "12.50s call     tests/x.py::test_slow\n0.40s setup    tests/y.py::test_fast\n" + WHOLE)


class TestTime(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def put(self, rel, text):
        p = self.d / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def test_whole_and_other_split_and_copies_count_once(self):
        self.put("t0/g1.txt", WHOLE)
        self.put("bvh/saved-base/base.txt", WHOLE)          # an identical copy: one run, not two
        self.put("wo1/affected.txt", PART)
        out = run_times.report([self.d])
        self.assertIn("runs 2, 0:11 in all", out)
        self.assertIn("whole-suite runs 1, 0:10", out)
        self.assertIn("other runs 1, 0:01", out)

    def test_a_gate_summary_is_not_a_second_run(self):
        self.put("t-final/g1_tests.txt", WHOLE)
        self.put("t-final/summary.txt", "GATE CAPTURE - T-1 / t-final\nEND g1_tests rc=1 elapsed=601s\n" + WHOLE)
        self.assertIn("runs 1, 0:10 in all", run_times.report([self.d]))

    def test_unittest_summary_and_files_without_a_run(self):
        self.put("a/unit.txt", UNIT)
        self.put("a/report.txt", "WORK ORDER 3 DONE\n")
        self.assertIn("runs 1,", run_times.report([self.d]))

    def test_slowest_tests_from_durations(self):
        self.put("t-final/g1.txt", DUR)
        out = run_times.report([self.d])
        self.assertIn("12.50s tests/x.py::test_slow", out)
        self.assertLess(out.index("test_slow"), out.index("test_fast"))

    def test_counts_exclude_skipped(self):
        self.assertEqual(run_times.run_of(WHOLE), (102, 600.0))

    BURST = ("[burst] 25 machines x 4 workers, 3 file(s) sent, snapshot burst-shop\n===== PART 1 of 2 (exit 0) =====\n"
             "created: 4/4 workers\n===== 60 passed in 70.00s (0:01:10) =====\n===== PART 2 of 2 (exit 1) =====\n===== 1 failed, 39 passed in 80.00s =====\n"
             "===== BURST SUMMARY: 25 machines, 1712s of machine time =====\n===== 1 failed, 99 passed in 92.84s (0:01:32) =====\n")
    BURST_FIRST = ("===== SHARD 1/2 (exit=0, boot=1.50s, up=0.50s, unpack=0.10s, pytest=900.00s) =====\n===== 60 passed, 2 skipped in 70.00s =====\n"
                   "===== SHARD 2/2 (exit=0, boot=1.40s, up=0.40s, unpack=0.10s, pytest=896.00s) =====\n"
                   "===== 40 passed in 80.00s =====\n===== BURST DAYTONA SUMMARY =====\nshards=2 exit_code=0 total_wall_s=92.55\n"
                   "  shard 1: 60 passed, 2 skipped in 70.00s\n  shard 2: 40 passed in 80.00s\n")

    def test_a_burst_run_counts_every_machines_tests_and_its_own_clock(self):
        self.assertEqual(run_times.run_of(self.BURST), (100, 92.84))
        self.assertEqual(run_times.run_of(self.BURST_FIRST), (100, 92.55))
        self.put("t1/g1_tests.txt", self.BURST)
        self.put("t-final/g1_tests.txt", WHOLE)
        out = run_times.report([self.d])
        self.assertIn("whole-suite runs 2, 0:12", out)
        self.assertIn("in Burst 1 of these, 0:02, machine time 0:29", out)
        self.put("t2/g1_tests.txt", self.BURST_FIRST)                         # the older form: machine time from its shard lines
        self.assertIn("in Burst 2 of these, 0:03, machine time 0:59", run_times.report([self.d]))

    def say(self, *service, row=None):
        if row is not None:
            self.put("p/PROFILE.md", f"| Field | Value |\n|---|---|\n| Burst (add-on) | {row} |\n")
        return run_times.suggest([self.d / "r"], list(service), self.d / "p/PROFILE.md")

    def run_text(self, n, secs, workers=0):
        return (f"created: {workers}/{workers} workers\n" if workers else "") + f"===== {n} passed in {secs:.2f}s =====\n"

    def test_suggest_says_nothing_when_there_is_nothing_to_gain(self):
        self.assertEqual(self.say(), "")
        self.put("r/g1_tests.txt", self.run_text(900, 299, 4))
        self.assertEqual(self.say(), "")
        self.put("r/unit.txt", "Ran 900 tests in 2000.0s\n\nOK\n")               # Burst is for pytest
        self.assertEqual(self.say(), "")

    def test_suggest_puts_free_workers_first_then_burst(self):
        self.put("r/a/g1_tests.txt", self.run_text(900, 700))
        self.put("r/a/affected.txt", self.run_text(40, 20))
        self.assertIn("900 tests took 11 min 40 s in one process. Try this machine's own workers first", self.say())
        self.put("r/b/g1_tests.txt", self.run_text(900, 400, 6))                  # the quickest whole run decides
        self.assertIn("900 tests took 6 min 40 s with 6 workers. The Burst add-on", self.say())
        self.put("r/c/g1_tests.txt", self.BURST)
        self.assertEqual(self.say(), "")

    def test_suggest_is_honest_about_database_tests(self):
        self.put("r/g1_tests.txt", self.run_text(900, 120, 6))
        self.put("r/g2_db.txt", self.run_text(300, 500))
        self.assertIn("8 min 20 s of 10 min 20 s is tests that need a service on this machine. Burst won't help", self.say("g2_db"))

    def test_a_no_is_kept_until_the_time_doubles(self):
        self.put("r/g1_tests.txt", self.run_text(900, 700, 6))
        self.assertEqual(self.say(row='`no (2026-12-15, "not now", whole suite 6 min)`'), "")
        self.assertIn("Burst add-on", self.say(row='no (2026-12-15, "not now", whole suite 5.5 min)'))
        self.assertIn("Burst add-on", self.say(row="`off`"))
        self.assertEqual(self.say(row="`on`: PROVED 2026-12-15: 900 tests"), "")

    def test_slow_local_runs_are_listed_slowest_first_and_burst_and_service_gates_left_out(self):
        self.put("wo7/try-1.txt", self.run_text(40, 20))                      # a quick check while iterating: fine
        self.put("wo7/try-2.txt", self.run_text(41, 312.4))
        self.put("wo7/try-3.txt", self.run_text(42, 75))
        self.put("wo7/affected.txt", self.BURST)                               # in Burst: not on this machine
        self.put("wo7/g2_db.txt", self.run_text(300, 500))                     # a database gate the foreman names
        out = run_times.slow_local([self.d / "wo7"], ["g2_db"])
        self.assertTrue(out.startswith("LOCAL RUNS OVER 60 s: 2, 0:06 in all, not in Burst, leaving out g2_db"), out)
        self.assertLess(out.index("wo7/try-2.txt"), out.index("wo7/try-3.txt"))
        for gone in ("try-1", "affected", "g2_db.txt"):
            self.assertNotIn(gone, out)
        self.assertIn("312.4s     41 tests  wo7/try-2.txt  TRY", out)
        self.assertIn("; 2 of them TRY runs while iterating", out.splitlines()[0])
        self.put("wo7/before.txt", self.run_text(300, 90))                     # run once: listed, not marked
        out = run_times.slow_local([self.d / "wo7"], ["g2_db"])
        self.assertIn("wo7/before.txt\n", out + "\n")
        self.assertIn("; 2 of them TRY runs", out)
        self.assertIn("local runs over 60 s 4, 0:16   (not in Burst", run_times.report([self.d / "wo7"]))
        self.assertEqual(run_times.slow_local([self.d / "wo7"], ["g2_db"], limit=400), "")
        self.assertIn("g2_db.txt", run_times.slow_local([self.d / "wo7"], []))
        self.assertEqual(run_times.main([str(self.d / "wo7"), "--slow-local", "--limit", "1000"]), 0)

    def test_empty_and_bad_folder(self):
        self.assertEqual(run_times.report([self.d]), "runs 0")
        self.assertEqual(run_times.main([str(self.d / "nope")]), 2)


if __name__ == "__main__":
    unittest.main()
