#!/usr/bin/env python3
"""Tests for commission.py: python skills/f-commission/test_commission.py"""
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import commission as c  # noqa: E402


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = c.main(list(argv))
    return code, out.getvalue(), err.getvalue()


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.f = os.path.join(self.dir, "COMMISSION.json")
        self.ok("init", "--slug", "shop", "--name", "shop launch", "--charter", "foreman/commissions/shop/C.md",
                "--commit", "3f9a2c1", "--approved", "2026-10-02", "--outcome", "A customer can buy a book.")
        self.ok("goal", "--id", "1", "--name", "Find and keep books", "--how", "12 checks", "--unit", "checks",
                "--better", "higher", "--start", "3", "--target", "12")
        self.ok("goal", "--id", "2", "--name", "Packing in a minute", "--how", "slowest of 50 orders", "--unit", "s",
                "--better", "lower", "--start", "95", "--target", "60")
        self.ok("budget", "extras", "--limit", "40")
        self.ok("budget", "testing", "--limit", "60")

    def ok(self, *argv):
        code, out, err = run(self.f, *argv)
        self.assertEqual(code, 0, f"{argv}: {err}")
        return out

    def refused(self, *argv, says=""):
        code, out, err = run(self.f, *argv)
        self.assertEqual(code, 2, f"{argv} should be refused, printed {out!r}")
        self.assertIn(says, err)
        return err

    def data(self):
        with open(self.f, encoding="utf-8") as fh:
            return json.load(fh)

    def status(self, now="2026-10-12T14:00:00+00:00"):
        return json.loads(self.ok("status", "--now", now))

    def goal(self, gid):
        return next(g for g in self.status()["goals"] if g["id"] == gid)

    def grant(self):
        self.ok("grant", "--at", "2026-10-02T09:00:00+00:00")

    def merge(self, job, sha="abc1234"):
        self.ok("merged", "--job", job, "--sha", sha)


class Setup(Base):
    def test_started_once(self):
        self.refused("init", "--slug", "x", "--name", "x", "--charter", "c", "--commit", "1", "--approved", "d",
                     "--outcome", "o", says="started once")

    def test_goals_are_fixed_by_the_grant(self):
        self.grant()
        self.refused("goal", "--id", "3", "--name", "n", "--how", "h", "--unit", "u", "--better", "higher",
                     "--start", "0", "--target", "1", says="fixed once the grant is used")

    def test_a_target_on_the_wrong_side_is_refused(self):
        self.refused("goal", "--id", "3", "--name", "n", "--how", "h", "--unit", "s", "--better", "lower",
                     "--start", "10", "--target", "20", says="not on the lower side")

    def test_the_grant_needs_goals_and_both_budgets(self):
        f2 = os.path.join(self.dir, "C2.json")
        run(f2, "init", "--slug", "y", "--name", "y", "--charter", "c", "--commit", "1", "--approved", "d", "--outcome", "o")
        code, _, err = run(f2, "grant")
        self.assertEqual(code, 2)
        self.assertIn("no goals", err)

    def test_before_the_grant_nothing_is_measured(self):
        self.refused("measure", "--goal", "1", "--job", "01", "--value", "5", "--branch", "--evidence", "e",
                     says="after the grant")
        self.assertEqual(self.status()["state"], "not started")


class GoalStatus(Base):
    def setUp(self):
        super().setUp()
        self.grant()

    def test_not_started_until_measured(self):
        self.assertEqual(self.goal(1)["status"], "not started")

    def test_a_branch_value_is_pending_and_does_not_count(self):
        self.ok("measure", "--goal", "1", "--job", "05", "--value", "9", "--branch", "--evidence", "e")
        g = self.goal(1)
        self.assertEqual(g["status"], "on a branch")
        self.assertIsNone(g["now"])
        self.assertAlmostEqual(g["pending"], 6 / 9)

    def test_merging_makes_the_branch_value_count(self):
        self.ok("measure", "--goal", "1", "--job", "05", "--value", "9", "--branch", "--evidence", "e")
        self.merge("05")
        g = self.goal(1)
        self.assertEqual((g["status"], g["now"], g["last_job"]), ("moving", 9, "05"))
        self.assertIsNone(g["pending"])

    def test_a_merged_value_needs_a_merged_job(self):
        self.refused("measure", "--goal", "1", "--job", "07", "--value", "9", "--merged", "--evidence", "e",
                     says="is not merged")

    def test_at_target(self):
        self.ok("measure", "--goal", "1", "--job", "04", "--value", "12", "--branch", "--evidence", "e")
        self.merge("04")
        self.assertEqual(self.goal(1)["status"], "at target")
        self.assertEqual(self.status()["at_target"], 1)

    def test_lower_is_better(self):
        self.ok("measure", "--goal", "2", "--job", "02", "--value", "71", "--branch", "--evidence", "e")
        self.merge("02")
        g = self.goal(2)
        self.assertEqual(g["status"], "moving")
        self.assertAlmostEqual(g["fraction"], 24 / 35)

    def test_fell_after_being_at_target(self):
        for job, v in (("03", "12"), ("04", "10")):
            self.ok("measure", "--goal", "1", "--job", job, "--value", v, "--branch", "--evidence", "e")
            self.merge(job)
        self.assertEqual(self.goal(1)["status"], "fell")

    def test_no_change_counts_then_stalls_at_the_charters_number(self):
        steps = (("02", "71", "moving"), ("03", "71", "no change ×1"), ("04", "71", "no change ×2"), ("05", "71", "stalled"))
        for job, v, want in steps:
            self.ok("measure", "--goal", "2", "--job", job, "--value", v, "--branch", "--evidence", "e")
            self.merge(job)
            self.assertEqual(self.goal(2)["status"], want, job)
        self.assertEqual(self.goal(2)["unchanged"], 3)

    def test_unchanged_from_the_start_counts_every_measurement(self):
        self.ok("measure", "--goal", "2", "--job", "02", "--value", "95", "--branch", "--evidence", "e")
        self.merge("02")
        self.assertEqual(self.goal(2)["status"], "no change ×1")

    def test_held_for_you(self):
        self.ok("measure", "--goal", "1", "--job", "05", "--value", "9", "--branch", "--evidence", "e")
        self.ok("wait", "held", "--job", "05", "--pr", "41", "--deferral", "a declined card shows a generic message",
                "--answer-in", "the Superintendent's session")
        self.assertEqual(self.goal(1)["status"], "held for you")
        self.assertEqual(self.status()["state"], "waiting for you")

    def test_a_goal_already_at_target_stays_at_target_while_a_job_is_held(self):
        self.ok("measure", "--goal", "1", "--job", "04", "--value", "12", "--branch", "--evidence", "e")
        self.merge("04")
        self.ok("measure", "--goal", "1", "--job", "05", "--value", "12", "--branch", "--evidence", "e")
        self.ok("wait", "held", "--job", "05", "--pr", "41", "--deferral", "d", "--answer-in", "s")
        self.assertEqual(self.goal(1)["status"], "at target")


class Merges(Base):
    def setUp(self):
        super().setUp()
        self.grant()

    def test_a_held_job_is_never_merged(self):
        self.ok("wait", "held", "--job", "05", "--pr", "41", "--deferral", "d", "--answer-in", "s")
        self.refused("merged", "--job", "05", "--sha", "abc", says="held for the owner")
        self.ok("clear", "--id", "1")
        self.merge("05")

    def test_a_job_merges_once(self):
        self.merge("05")
        self.refused("merged", "--job", "05", "--sha", "def", says="already recorded")


class Budgets(Base):
    def test_spend_past_the_limit_is_a_stop_never_a_record(self):
        before = self.data()
        for says in ("39 + 2 would pass the limit 40", "`wait call` when other work can go on", "`wait stop` when none can"):
            self.refused("spend", "extras", "--spent", "39", "--reserved", "2", says=says)
        self.assertEqual(self.data(), before)
        self.ok("wait", "stop", "--text", "The spend cap is reached.")
        self.assertEqual(self.status()["state"], "stopped")

    def test_a_budget_of_zero_is_the_owners_and_any_spend_is_a_stop(self):
        self.assertIn("none, so any spend is a stop", self.ok("budget", "extras", "--limit", "0"))
        self.refused("budget", "testing", "--limit", "-1", says="0 or more")
        self.ok("grant", "--at", "2026-10-02T09:00:00+00:00")
        b = self.status()["budgets"]["extras"]
        self.assertEqual((b["none"], b["limit"], b["percent"], b["next_check"]), (True, 0, 0, None))
        self.assertIs(self.status()["budgets"]["testing"]["none"], False)
        self.ok("spend", "extras", "--spent", "0", "--reserved", "0")
        self.refused("spend", "extras", "--spent", "0", "--reserved", "0.10", says="would pass the limit 0")
        # raising it is a change of the charter, like any other, and leaves no mark of the zero behind
        self.ok("amend", "--commit", "9e8d7c6", "--approved", "2026-10-20")
        self.ok("budget", "extras", "--limit", "15")
        self.ok("grant", "--at", "2026-10-20T09:00:00+00:00")
        self.assertNotIn("none", self.data()["budgets"]["extras"])
        self.ok("spend", "extras", "--spent", "0", "--reserved", "0.10")

    def test_a_budget_nobody_set_stops_the_grant(self):
        d = self.data()
        d["budgets"]["testing"]["limit"] = 0        # as `init` leaves it
        with open(self.f, "w", encoding="utf-8") as fh:
            json.dump(d, fh)
        self.refused("grant", says="both budgets need a limit")

    def test_percent_counts_spent_plus_reserved_and_names_the_next_check(self):
        self.ok("spend", "testing", "--spent", "23.10", "--reserved", "4.20")
        b = self.status()["budgets"]["testing"]
        self.assertEqual(b["percent"], 46)
        self.assertEqual(b["next_check"], 0.5)
        self.ok("spend", "extras", "--spent", "12.40", "--reserved", "3.00")
        self.assertEqual(self.status()["budgets"]["extras"]["percent"], 39)   # 38.5 rounds half up
        self.ok("spend", "testing", "--spent", "31", "--reserved", "0")
        self.assertEqual(self.status()["budgets"]["testing"]["next_check"], 0.75)


class StateAndHealth(Base):
    def setUp(self):
        super().setUp()
        self.grant()

    def test_states(self):
        self.assertEqual(self.status()["state"], "at work")
        self.ok("wait", "call", "--topic", "packing time", "--goal", "2", "--text", "t", "--recommendation", "r",
                "--answer-in", "s", "--meanwhile", "m")
        self.assertEqual(self.status()["state"], "waiting for you")
        self.ok("wait", "stop", "--text", "the plan changed since you approved it")
        self.assertEqual(self.status()["state"], "stopped")

    def test_quiet_after_the_limit(self):
        self.ok("heard", "--at", "2026-10-12T12:00:00+00:00")
        self.assertFalse(self.status("2026-10-12T13:59:00+00:00")["quiet"])
        self.assertTrue(self.status("2026-10-12T14:01:00+00:00")["quiet"])

    def test_close_needs_nothing_waiting_and_then_refuses_changes(self):
        self.ok("wait", "stop", "--text", "t")
        self.refused("close", "--met", "--walked", "2026-11-01", says="items still wait")
        self.ok("clear", "--id", "1")
        self.ok("close", "--met", "--walked", "2026-11-01", "--next", "none: \"that was all\"")
        self.assertEqual(self.status()["state"], "finished")
        self.refused("drift", "--job", "05", "--text", "t", says="closed")

    def test_health_counts(self):
        self.ok("drift", "--job", "05", "--text", "an order noted as sent when it was only prepared")
        self.ok("reset", "--recovered")
        self.ok("reset")
        self.ok("restart")
        self.ok("audit", "--unguarded", "0")
        self.ok("words", "--count", "37")
        self.refused("words", "--count", "30", says="only grows")
        h = self.data()["health"]
        self.assertEqual((h["resets"], h["recovered"], h["restarts"], h["owner_words"], len(h["drift"])), (2, 1, 1, 37, 1))

    def test_an_added_job_says_why_and_which_goals(self):
        self.refused("add-job", "--job", "11", "--serves", "9", "--why", "x", says="no goal 9")
        self.ok("add-job", "--job", "11", "--serves", "2", "--why", "the delay can't be traced without each order's timeline")
        self.assertEqual(self.data()["jobs"][0]["serves"], [2])

    def test_waits_on(self):
        self.ok("waits-on", "--goal", "1", "--job", "07", "--text", "4 refund checks wait on decision 07")
        self.assertEqual(self.goal(1)["waits_on"][0]["job"], "07")
        self.ok("clear-waits-on", "--goal", "1", "--job", "07")
        self.refused("clear-waits-on", "--goal", "1", "--job", "07", says="was not waiting")


class Files(unittest.TestCase):
    def test_a_missing_file_is_a_file_error(self):
        code, _, err = run(os.path.join(tempfile.mkdtemp(), "none.json"), "status")
        self.assertEqual(code, 3)

    def test_writes_are_whole(self):
        d = tempfile.mkdtemp()
        f = os.path.join(d, "C.json")
        run(f, "init", "--slug", "z", "--name", "z", "--charter", "c", "--commit", "1", "--approved", "d", "--outcome", "o")
        self.assertEqual(sorted(os.listdir(d)), ["C.json"])



class ReviewFixes(Base):
    """Inputs that once corrupted the record or slipped past a refusal (review B)."""

    def test_numbers_must_be_finite(self):
        self.grant()
        self.refused("measure", "--goal", "1", "--job", "05", "--value", "nan", "--branch", "--evidence", "e", says="finite")
        self.refused("spend", "extras", "--spent", "inf", "--reserved", "0", says="finite")

    def test_times_are_checked_and_a_trailing_z_is_read(self):
        self.refused("grant", "--at", "yesterday 14:00", says="not an ISO time")
        self.ok("grant", "--at", "2026-10-02T09:00:00Z")
        self.assertEqual(self.data()["granted"], "2026-10-02T09:00:00+00:00")
        self.ok("heard", "--at", "2026-10-12T13:00:00Z")
        self.assertFalse(self.status()["quiet"])

    def test_budgets_are_fixed_by_the_grant(self):
        self.grant()
        self.refused("budget", "extras", "--limit", "1000000", says="new charter commit")

    def test_a_merged_job_is_measured_as_merged(self):
        self.grant()
        self.merge("05")
        self.refused("measure", "--goal", "1", "--job", "05", "--value", "9", "--branch", "--evidence", "e", says="--merged")

    def test_now_follows_the_order_of_merges(self):
        self.grant()
        self.ok("measure", "--goal", "1", "--job", "A", "--value", "9", "--branch", "--evidence", "e")
        self.ok("measure", "--goal", "1", "--job", "B", "--value", "5", "--branch", "--evidence", "e")
        self.ok("merged", "--job", "B", "--sha", "b", "--at", "2026-10-05T10:00:00+00:00")
        self.ok("merged", "--job", "A", "--sha", "a", "--at", "2026-10-06T10:00:00+00:00")
        g = self.goal(1)
        self.assertEqual((g["now"], g["last_job"]), (9, "A"))

    def test_a_record_that_is_not_an_object_is_refused(self):
        with open(self.f, "w", encoding="utf-8") as fh:
            fh.write("[]")
        self.refused("heard", says="not a commission record")

    def test_writers_at_once_lose_nothing_and_leave_no_temp_files(self):
        import subprocess
        self.grant()
        tool = os.path.join(os.path.dirname(os.path.abspath(__file__)), "commission.py")
        ps = [subprocess.Popen([sys.executable, tool, self.f, "reset", "--recovered"], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE) for _ in range(8)]
        codes = [p.wait() for p in ps]
        for p in ps:
            p.stderr.close()
        self.assertEqual(codes, [0] * 8)
        self.assertEqual(self.data()["health"]["resets"], 8)
        self.assertEqual(sorted(os.listdir(self.dir)), ["COMMISSION.json"])


class Amend(Base):
    """A charter change: a new commit, then the owner's new grant line (code review)."""

    def test_a_job_measured_on_its_branch_and_again_once_merged_counts_once(self):
        self.grant()
        self.ok("measure", "--goal", "1", "--job", "05", "--value", "5", "--branch", "--evidence", "e")
        self.merge("05")
        self.ok("measure", "--goal", "1", "--job", "05", "--value", "5", "--merged", "--evidence", "e")
        g = self.goal(1)
        self.assertEqual((g["status"], g["now"], g["unchanged"]), ("moving", 5, 0))

    def test_the_route_from_amend_to_the_new_grant(self):
        self.refused("amend", "--commit", "9e8d7c6", says="nothing is granted yet")
        self.grant()
        self.ok("spend", "extras", "--spent", "30", "--reserved", "5")
        self.ok("amend", "--commit", "9e8d7c6", "--approved", "2026-10-20")
        self.assertEqual(self.status()["state"], "waiting for you")
        self.assertEqual(self.data()["charter"]["commit"], "9e8d7c6")
        self.ok("amend", "--commit", "aaaa111")                 # a second amend before the grant replaces the first
        self.ok("amend", "--commit", "9e8d7c6")
        self.assertEqual(self.data()["amend"]["from"], "3f9a2c1")
        self.refused("measure", "--goal", "1", "--job", "05", "--value", "5", "--branch", "--evidence", "e", says="no work is recorded")
        self.refused("spend", "extras", "--spent", "31", "--reserved", "5", says="no work is recorded")
        self.refused("close", "--met", "--walked", "2026-10-20", "--next", "x y", says="new grant line")
        self.refused("budget", "extras", "--limit", "20", says="already spent or booked")
        self.ok("budget", "extras", "--limit", "80")
        self.ok("goal", "--id", "1", "--name", "Find and keep books", "--how", "14 checks", "--unit", "checks",
                "--better", "higher", "--start", "3", "--target", "14")
        self.ok("grant", "--at", "2026-10-20T09:00:00+00:00")
        d = self.data()
        self.assertEqual((self.status()["state"], d["budgets"]["extras"]["limit"], d["goals"][0]["target"]), ("at work", 80, 14))
        self.assertEqual(d["charter"]["history"], [{"commit": "3f9a2c1", "until": "2026-10-20T09:00:00+00:00"}])
        self.assertEqual(d["granted"], "2026-10-02T09:00:00+00:00")
        self.refused("budget", "extras", "--limit", "90", says="amend --commit")
        self.refused("grant", says="already recorded")

    def test_an_amend_can_be_cancelled_and_needs_a_real_commit(self):
        self.grant()
        self.refused("amend", "--commit", "not-a-sha", says="hex")
        self.refused("amend", "--commit", "3f9a2c1000000000000000000000000000000000", says="already granted")
        self.ok("amend", "--commit", "0000bad")
        self.ok("amend", "--cancel")
        d = self.data()
        self.assertEqual((d["charter"]["commit"], d.get("amend")), ("3f9a2c1", None))
        self.refused("amend", "--cancel", says="no amend is open")

    def test_a_cancelled_amend_leaves_nothing_the_owner_did_not_grant(self):
        self.grant()
        before = self.data()
        self.ok("amend", "--commit", "9e8d7c6", "--approved", "2026-11-11", "--stall-after", "9")
        self.ok("budget", "extras", "--limit", "80")
        self.ok("goal", "--id", "1", "--name", "Find and keep books", "--how", "14 checks", "--unit", "checks",
                "--better", "higher", "--start", "3", "--target", "5")
        self.ok("goal", "--id", "2", "--name", "Fast search", "--how", "p95", "--unit", "ms",
                "--better", "lower", "--start", "900", "--target", "300")
        self.ok("amend", "--commit", "aaaa111")                 # a corrected typo keeps the first snapshot
        self.ok("amend", "--cancel")
        d = self.data()
        for key in ("goals", "budgets", "stall_after"):
            self.assertEqual(d[key], before[key], key)
        self.assertEqual((d["charter"]["commit"], d["charter"]["approved"], d.get("amend")),
                         (before["charter"]["commit"], before["charter"]["approved"], None))
        self.assertEqual(self.status()["state"], "at work")
        self.assertNotIn("before", json.dumps(self.status()))

    def test_a_later_measurement_of_an_earlier_job_counts_from_its_own_time(self):
        self.grant()
        self.ok("measure", "--goal", "1", "--job", "A", "--value", "9", "--branch", "--evidence", "e", "--at", "2026-10-03T10:00:00+00:00")
        self.ok("merged", "--job", "A", "--sha", "a", "--at", "2026-10-04T10:00:00+00:00")
        self.ok("measure", "--goal", "1", "--job", "B", "--value", "12", "--branch", "--evidence", "e", "--at", "2026-10-05T10:00:00+00:00")
        self.ok("merged", "--job", "B", "--sha", "b", "--at", "2026-10-06T10:00:00+00:00")
        self.ok("measure", "--goal", "1", "--job", "A", "--value", "4", "--merged", "--evidence", "e", "--at", "2026-10-07T10:00:00+00:00")
        g = self.goal(1)
        self.assertEqual((g["now"], g["last_job"], g["status"]), (4, "A", "fell"))

    def test_an_amend_can_change_the_goal_in_a_sentence_and_a_cancel_puts_it_back(self):
        self.grant()
        self.ok("amend", "--commit", "9e8d7c6", "--outcome", "A customer can buy and return a book.")
        self.assertEqual(self.data()["outcome"], "A customer can buy and return a book.")
        self.ok("amend", "--commit", "aaaa111")
        self.ok("amend", "--cancel")
        self.assertEqual(self.data()["outcome"], "A customer can buy a book.")
        self.refused("amend", "--commit", "9e8d7c6", "--outcome", " ", says="--outcome")

    def test_an_amend_can_change_the_stall_trigger(self):
        self.grant()
        self.ok("amend", "--commit", "9e8d7c6", "--stall-after", "5")
        self.assertEqual(self.data()["stall_after"], 5)


class TakeOut(Base):
    """The owner leaves a goal for later: it is out of the commission, and not one that was missed."""

    def test_only_with_a_change_of_the_charter_and_with_a_reason(self):
        self.refused("take-out", "--goal", "9", "--why", "later", says="no goal 9")
        self.grant()
        self.refused("take-out", "--goal", "2", "--why", "after launch", says="amend --commit")
        self.ok("amend", "--commit", "9e8d7c6")
        self.refused("take-out", "--goal", "2", "--why", "  ", says="in the owner's words")
        self.ok("take-out", "--goal", "2", "--why", "after launch")
        self.ok("grant")
        s = self.status()
        self.assertEqual([g["id"] for g in s["goals"]], [1])
        self.assertEqual([(g["id"], g["name"], g["why"]) for g in s["taken_out"]], [(2, "Packing in a minute", "after launch")])
        self.refused("measure", "--goal", "2", "--job", "05", "--value", "70", "--branch", "--evidence", "e", says="no goal 2")

    def test_before_the_grant_it_is_only_a_draft(self):
        self.ok("take-out", "--goal", "2", "--why", "too much for one go")
        self.assertEqual([g["id"] for g in self.data()["goals"]], [1])

    def test_it_no_longer_holds_the_end_up(self):
        self.grant()
        self.ok("measure", "--goal", "1", "--job", "05", "--value", "12", "--branch", "--evidence", "e")
        self.merge("05")
        self.assertEqual((self.status()["at_target"], len(self.status()["goals"])), (1, 2))
        self.ok("amend", "--commit", "9e8d7c6")
        self.ok("take-out", "--goal", "2", "--why", "after launch")
        self.assertEqual((self.status()["at_target"], len(self.status()["goals"])), (1, 1))

    def test_brought_back_it_has_its_measurements_the_merges_in_between_too(self):
        self.grant()
        self.ok("measure", "--goal", "2", "--job", "05", "--value", "80", "--branch", "--evidence", "e")
        self.ok("amend", "--commit", "9e8d7c6")
        self.ok("take-out", "--goal", "2", "--why", "later")
        self.ok("grant")
        self.merge("05")
        self.ok("amend", "--commit", "aaaa111")
        self.ok("goal", "--id", "2", "--name", "Packing in a minute", "--how", "slowest of 50 orders", "--unit", "s",
                "--better", "lower", "--start", "95", "--target", "50")
        self.ok("grant")
        d = self.data()
        self.assertEqual(([g["id"] for g in d["goals"]], d["taken_out"], d["goals"][1]["target"]), ([1, 2], [], 50))
        self.assertEqual((self.goal(2)["now"], self.goal(2)["status"]), (80, "moving"))
        self.assertFalse({"why", "out"} & set(d["goals"][1]))

    def test_cancelled_it_is_a_goal_again_as_it_was(self):
        self.grant()
        before = self.data()
        self.ok("amend", "--commit", "9e8d7c6")
        self.ok("take-out", "--goal", "1", "--why", "later")
        self.ok("amend", "--cancel")
        self.assertEqual((self.data()["goals"], self.status()["taken_out"]), (before["goals"], []))
        self.ok("amend", "--commit", "9e8d7c6")
        self.ok("take-out", "--goal", "1", "--why", "later")
        self.ok("grant")
        self.ok("amend", "--commit", "aaaa111")
        self.ok("goal", "--id", "1", "--name", "n", "--how", "h", "--unit", "u", "--better", "higher", "--start", "0", "--target", "1")
        self.ok("amend", "--cancel")
        self.assertEqual(([g["id"] for g in self.data()["goals"]], [g["id"] for g in self.status()["taken_out"]]), ([2], [1]))

    def test_with_every_goal_taken_out_nothing_can_be_granted(self):
        self.ok("take-out", "--goal", "1", "--why", "later")
        self.ok("take-out", "--goal", "2", "--why", "later")
        self.refused("grant", says="no goals")


class Next(Base):
    """A commission closes only with a word on what comes after it."""

    def setUp(self):
        super().setUp()
        self.grant()

    def beside(self, slug, *events):
        """Another commission of the same project."""
        there = os.path.join(os.path.dirname(self.dir), slug)
        os.makedirs(there, exist_ok=True)
        self.addCleanup(__import__("shutil").rmtree, there, True)
        f = os.path.join(there, "COMMISSION.json")
        for e in (("init", "--slug", slug, "--name", "n", "--charter", "c", "--commit", "1234567", "--approved", "d", "--outcome", "o"), *events):
            code, _, err = run(f, *e)
            self.assertEqual(code, 0, err)

    def test_it_asks_what_comes_next(self):
        for more in ((), ("--next", ""), ("--next", "  ")):
            self.refused("close", "--met", "--walked", "2026-11-01", *more, says="The next commission")
        self.assertEqual(self.status()["state"], "at work")

    def test_a_drafted_one_by_its_name(self):
        slug = "next-" + os.path.basename(self.dir)
        self.refused("close", "--met", "--walked", "d", "--next", slug, says="no commission of that name")
        self.refused("close", "--met", "--walked", "d", "--next", "none", says="no commission of that name")
        self.beside(slug)
        self.ok("close", "--met", "--walked", "d", "--next", f" {slug} ")
        self.assertEqual(self.status()["closed"]["next"], slug)

    def test_never_one_that_is_over_nor_itself(self):
        slug = "over-" + os.path.basename(self.dir)
        self.beside(slug, ("close", "--not-met", "--walked", "never started", "--next", "none: \"no\""))
        self.refused("close", "--met", "--walked", "d", "--next", slug, says="is closed")
        os.rename(self.dir, os.path.join(os.path.dirname(self.dir), "shop"))
        self.addCleanup(__import__("shutil").rmtree, os.path.join(os.path.dirname(self.dir), "shop"), True)
        self.f = os.path.join(os.path.dirname(self.dir), "shop", "COMMISSION.json")
        self.refused("close", "--met", "--walked", "d", "--next", "shop", says="this one")

    def test_or_in_words_when_it_has_no_board_yet_or_the_owner_wants_none(self):
        self.ok("close", "--not-met", "--walked", "not walked: she stopped it", "--next", "none: \"let's leave it there\"")
        self.assertEqual(self.status()["closed"]["next"], "none: \"let's leave it there\"")


if __name__ == "__main__":
    unittest.main(verbosity=1)
