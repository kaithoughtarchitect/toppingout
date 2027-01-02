#!/usr/bin/env python3
"""Tests for the board page's commission parts: python skills/f-board/test_commission_view.py

Builds a small records repo (git) with a board, a pinned charter and a COMMISSION.json made only through
commission.py events, renders it, and checks what the owner sees."""
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "f-commission"))
import commission  # noqa: E402
import commission_view  # noqa: E402
import render_board  # noqa: E402
os.environ["FOREMAN_BOARD_NO_OPEN"] = "dry"  # never open a browser here

NOW = "2026-10-12T14:30:00+00:00"


def git(cwd, *args):
    return subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, check=True).stdout.strip()


def board(goal_tags=True):
    jobs = [
        {"id": "01", "title": "Catalogue import", "state": "merged", "summary": "s", "pr": "#1", "merge": "3f9c2a1", "run": "J1"},
        {"id": "02", "title": "Basket", "state": "merged", "summary": "s", "pr": "#2", "merge": "8b14d07", "needs": ["01"], "run": "J2"},
        {"id": "03", "title": "Checkout", "state": "in-progress", "summary": "s", "needs": ["02"], "run": "J3",
         "requires": ["browser"]},
        {"id": "04", "title": "Refund policy", "state": "decision", "summary": "s", "decision": "Card only?"},
        {"id": "05", "title": "Go live", "state": "open", "summary": "s", "needs": ["03", "04"]},
    ]
    if goal_tags:
        for j, g in zip(jobs, ([1], [1], [2], [2], [1, 2])):
            j["serves"] = g
    return {"schema": 1, "version": 3, "updated": "2026-10-12", "next": "03",
            "project": {"title": "Shop", "head": {"outcome": "A customer can buy a book online."},
                        "commission": "../../commissions/shop/COMMISSION.json"},
            "publish": {"local_html": "board.html"}, "jobs": jobs, "log": ["v1", "v2", "v3"]}


class Base(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        git(self.root, "init", "-q")
        git(self.root, "config", "user.email", "t@example.invalid")
        git(self.root, "config", "user.name", "t")
        self.cdir = self.root / "foreman" / "commissions" / "shop"
        self.cdir.mkdir(parents=True)
        self.charter = self.cdir / "COMMISSION-CHARTER-shop.md"
        self.charter.write_text("# Commission charter: shop\n\n## Goal\n\nA customer can buy and get a book.\n", encoding="utf-8")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "charter")
        self.sha = git(self.root, "log", "-1", "--format=%h")
        self.bdir = self.root / "foreman" / "projects" / "shop"
        self.bdir.mkdir(parents=True)
        self.bpath = self.bdir / "BOARD.json"
        self.board = board()
        self.bpath.write_text(json.dumps(self.board), encoding="utf-8")
        self.cfile = self.cdir / "COMMISSION.json"
        self.ev("init", "--slug", "shop", "--name", "shop launch", "--charter", "foreman/commissions/shop/COMMISSION-CHARTER-shop.md",
                "--commit", self.sha, "--approved", "2026-10-02", "--outcome", "A customer can buy and get a book.",
                "--stall-after", "2")
        self.ev("goal", "--id", "1", "--name", "Find and keep books", "--how", "12 checks", "--unit", "checks",
                "--better", "higher", "--start", "3", "--target", "12")
        self.ev("goal", "--id", "2", "--name", "Pay and refund", "--how", "22 checks", "--unit", "checks",
                "--better", "higher", "--start", "9", "--target", "22")
        self.ev("budget", "extras", "--limit", "40")
        self.ev("budget", "testing", "--limit", "60")
        self.ev("grant", "--at", "2026-10-02T09:00:00+00:00")
        self.ev("heard", "--at", "2026-10-12T14:02:00+00:00")

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def ev(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = commission.main([str(self.cfile), *argv])
        self.assertEqual(code, 0, f"{argv}: {err.getvalue()}")

    def page(self, now=NOW, b=None):
        b = b or self.board
        render_board.validate(b)
        return render_board.render(b, False, render_board.commission_for(self.bpath, b), now)


class Page(Base):
    def test_no_commission_leaves_the_page_unchanged(self):
        b = board(goal_tags=False)
        del b["project"]["commission"]
        plain = render_board.render(b, False)
        self.assertNotIn('class="sup', plain)
        self.assertNotIn("Superintendent", plain)
        self.assertEqual(plain, render_board.render(b, False, None))

    def test_the_banner_names_the_superintendent_its_state_goal_and_goals(self):
        h = self.page()
        self.assertIn("<span>Waiting for your answer</span>", h)   # 04 is for the owner to decide
        self.assertIn("<b>2 of 5</b> jobs done · <b>1</b> being built now · <b>1</b> waiting for other jobs · <b>1</b> for you to decide", h)
        self.assertIn("A customer can buy and get a book.", h)
        self.assertIn("The Superintendent last wrote 12 Oct, 14:02", h)
        self.assertIn("run by a Superintendent", h)
        self.assertEqual(h.count('id="goal-'), 2)
        self.assertLess(h.index('class="glance'), h.index('id="needs-you"'))
        self.assertLess(h.index('id="needs-you"'), h.index('aria-label="Now"'))
        self.assertLess(h.index('aria-label="Now"'), h.index('id="superintendent-detail"'))

    def calm(self):
        """The same board with its question answered."""
        b = board()
        b["jobs"][3].update(kind="decision", state="resolved", resolution="Card only.")
        b["jobs"][3].pop("decision")
        return b

    def test_going_well_when_nothing_waits(self):
        h = self.page(b=self.calm())
        self.assertIn('class="glance ok"', h)
        self.assertIn("<span>Going well</span>", h)
        self.assertIn("Nothing waits on you.", h)
        self.assertNotIn("<b>Set up · 03</b>", h)       # a job at work has what it needs
        self.assertIn(">being built</span>", h)

    def test_what_is_owed_is_folded_and_asks_nothing(self):
        b = self.calm()
        b["project"]["owed"] = ["a small thing for later"]
        h = self.page(b=b)
        self.assertIn("<span>Going well</span>", h)
        needs = h.split('id="needs-you"')[1].split("</section>")[0]
        self.assertNotIn("a small thing for later", needs)
        self.assertIn("Owed, and notes for later <b>· 1</b>", h)

    def test_when_it_last_wrote_and_the_kept_messages_come_from_its_records(self):
        (self.cdir / "COMMISSION-RECORD-shop.md").write_text("UNIT 2026-10-12T16:20:00+02:00 | x\nUNIT soon | x\n", encoding="utf-8")
        (self.cdir / "OWNER-WORDS.md").write_text("# Words\n\n- 2026-10-02T09:00:00Z [typed] go\n- 2026-10-03T09:00:00Z [typed] yes\n", encoding="utf-8")
        h = self.page()
        self.assertIn("last wrote 12 Oct, 16:20", h)
        self.assertIn("your messages kept: <b>2</b>", h)

    def run_tool(self, *a):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            try:
                code = render_board.main(["render_board.py", str(self.bpath), *a])
            except render_board.Usage as e:
                return 2, str(e)
        return code, err.getvalue()

    def test_a_job_put_off_is_not_stuck_and_not_next(self):
        b = self.calm()
        b["jobs"] += [{"id": "06", "title": "Gift cards", "state": "open", "summary": "s", "serves": [2]}]
        b["jobs"][2]["serves"] = b["jobs"][4]["serves"] = [1]
        self.bpath.write_text(json.dumps(b), encoding="utf-8")
        self.assertEqual(self.run_tool("later", "06", "--why", "after <launch>")[0], 0)
        b = json.loads(self.bpath.read_text(encoding="utf-8"))
        self.assertEqual([x["id"] for x in render_board.eligible(b)], [])
        h = self.page(b=b)
        self.assertIn("<b>1</b> put off", h)
        self.assertIn('<span class="cm-st">put off</span>', h)
        self.assertIn("Put off: after &lt;launch&gt;", h)
        self.assertEqual(self.run_tool("start", "06", "--run", "J6")[0], 2)
        self.assertEqual(self.run_tool("later", "06", "--clear")[0], 0)
        self.assertEqual([x["id"] for x in render_board.eligible(json.loads(self.bpath.read_text(encoding="utf-8")))], ["06"])
        self.assertIn("is for an open job", self.run_tool("later", "03", "--why", "x")[1])

    def test_an_open_pull_request_shows_on_the_job(self):
        self.assertEqual(self.run_tool("pr", "03", "--pr", "#41")[0], 0)
        self.assertIn("pull request open, last checks", (self.bdir / "board.html").read_text(encoding="utf-8"))
        self.assertEqual(self.run_tool("pr", "05", "--pr", "#42")[0], 2)

    def test_each_event_makes_the_page_again(self):
        page = self.bdir / "board.html"
        self.ev("heard", "--at", "2026-10-12T14:03:00+00:00")
        self.assertFalse(page.exists())                 # a board whose page was never made stays without one
        self.assertEqual(self.run_tool("render")[0], 0)
        self.ev("wait", "call", "--topic", "Packing time", "--text", "t", "--recommendation", "r", "--answer-in", "here", "--meanwhile", "m")
        self.assertIn("Your call · Packing time", page.read_text(encoding="utf-8"))
        self.ev("clear", "--id", "1")
        self.assertNotIn("Your call · Packing time", page.read_text(encoding="utf-8"))

    def test_a_page_that_cannot_be_made_does_not_fail_the_event(self):
        self.assertEqual(self.run_tool("render")[0], 0)
        self.bpath.write_text("{", encoding="utf-8")
        self.ev("heard", "--at", "2026-10-12T14:04:00+00:00")
        self.assertIn("14:04", json.loads(self.cfile.read_text(encoding="utf-8"))["last_heard"])

    def test_a_held_merge_shows_the_same_everywhere(self):
        self.ev("measure", "--goal", "2", "--job", "03", "--value", "18", "--branch", "--evidence", "e")
        self.ev("wait", "held", "--job", "03", "--pr", "41", "--deferral", "a declined card shows a generic message",
                "--answer-in", "the Superintendent's session")
        h = self.page()
        self.assertIn("<span>Waiting for your answer</span>", h)
        self.assertIn("<b>Held for you · 03</b>", h)
        self.assertIn("<b>1</b> held for you · ", h)   # at a glance
        self.assertNotIn("being built now", h)
        self.assertIn("<li>a declined card shows a generic message</li>", h)
        self.assertIn('<span class="nm">held for you</span>', h)          # Now
        self.assertIn(">03 · held</text>", h)           # the fishbone plate
        self.assertIn('<span class="pill in-progress">held for you</span>', h)   # the job card
        self.assertIn('title="held for you">held<', h)  # the jobs table
        self.assertNotIn("<b>Set up · 03</b>", h)       # a job that has run needs no set-up row
        self.assertIn("held for you</span></li>", h)    # goal 2's status in the detail box
        self.assertIn("18/22 on job 03's branch: counts once it is merged", h)
        needs = h.index('id="needs-you"')
        self.assertLess(h.index("Held for you · 03", needs), h.index("Decide · 04", needs))

    def test_every_job_shows_the_goal_it_serves(self):
        h = self.page()
        self.assertEqual(h.count('class="cm-serves">serves: '), 5)
        self.assertIn("serves: all goals", h)
        self.assertIn("<dt>Serves</dt><dd>Pay and refund</dd>", h)

    def test_a_decision_row_says_which_goal_it_unblocks(self):
        self.ev("waits-on", "--goal", "2", "--job", "04", "--text", "4 refund checks wait on it")
        self.assertIn("Unblocks the goal Pay and refund: 4 refund checks wait on it", self.page())

    def test_a_call_and_a_stop(self):
        self.ev("wait", "call", "--topic", "Packing time", "--goal", "1", "--text", "No change after 2 jobs",
                "--recommendation", "trace first", "--answer-in", "the session", "--meanwhile", "05 waits.")
        h = self.page()
        self.assertIn("<b>Your call · Packing time</b>", h)
        self.ev("wait", "stop", "--text", "a security-class finding in 03")
        h = self.page()
        self.assertIn("<span>Stopped: it needs you</span>", h)
        self.assertIn("<b>Stopped</b><span>a security-class finding in 03</span>", h)

    def test_the_plan_pin(self):
        self.assertIn("Your plan: unchanged since you approved it", self.page())
        self.charter.write_text(self.charter.read_text(encoding="utf-8") + "\nAn edit after the grant.\n", encoding="utf-8")
        h = self.page()
        self.assertIn("Your plan changed since you approved it", h)
        self.assertIn("<span>Stopped: it needs you</span>", h)

    def test_quiet_after_the_limit(self):
        self.assertIn("<span>Nothing heard since 12 Oct, 14:02</span>", self.page("2026-10-13T09:00:00+00:00", self.calm()))

    def test_finished(self):
        self.ev("close", "--met", "--walked", "2026-11-01", "--next", "the web <shop>, once its board is made")
        h = self.page()
        self.assertIn("<span>Finished: the goal is met</span>", h)
        self.assertIn("walked <b>2026-11-01</b>", h)
        self.assertIn("next <b>the web &lt;shop&gt;, once its board is made</b>", h)
        d = json.loads(self.cfile.read_text(encoding="utf-8"))
        del d["closed"]["next"]                        # closed by an earlier version
        self.cfile.write_text(json.dumps(d), encoding="utf-8")
        self.assertIn("walked <b>2026-11-01</b></p>", self.page())

    def test_a_goal_taken_out_is_named_with_its_reason_and_no_longer_counted(self):
        self.assertIn('id="goal-2"', self.page())
        self.ev("add-job", "--job", "11", "--serves", "2", "--why", "refunds by card")
        self.ev("amend", "--commit", "abcdef1")
        self.ev("take-out", "--goal", "2", "--why", "after <launch>")
        self.ev("grant")
        h = self.page()
        self.assertNotIn('id="goal-2"', h)
        self.assertRegex(h, r"Taken out: <b>[^<]+</b>: after &lt;launch&gt;")
        self.assertNotIn("not in the commission", h)
        self.assertIn("serves: Find and keep books, Pay and refund (taken out)", h)
        self.assertIn("for Pay and refund (taken out): refunds by card", h)

    def test_a_missing_commission_file_is_shown_not_hidden(self):
        self.cfile.unlink()
        h = self.page()
        self.assertIn("the board names a commission whose file is missing", h)
        self.assertNotIn("Going well", h)

    def test_a_damaged_commission_file_is_shown_not_a_crash(self):
        good = self.cfile.read_text(encoding="utf-8")
        for broken in ('{"version": 1}', "[]", None):
            if broken is None:
                d = json.loads(good)
                d["last_heard"] = "yesterday 14:00"
                broken = json.dumps(d)
            self.cfile.write_text(broken, encoding="utf-8")
            h = self.page()
            self.assertIn("the commission file can", h)
            self.assertNotIn("Going well", h)

    def test_only_a_web_address_becomes_a_link(self):
        self.ev("wait", "held", "--job", "03", "--pr", "41", "--deferral", "d", "--answer-in", "here", "--url", "javascript:alert(1)")
        h = self.page()
        self.assertNotIn("javascript:", h.split("<script")[0])
        self.assertIn("pull request #41", h)

    def test_the_open_page_checks_its_own_clock_for_a_silent_superintendent(self):
        self.ev("heard")
        env = os.environ.pop("FOREMAN_BOARD_NOW", None)
        try:
            live = render_board.render(self.board, False, render_board.commission_for(self.bpath, self.board), None)
        finally:
            if env is not None:
                os.environ["FOREMAN_BOARD_NOW"] = env
        self.assertIn('data-heard="', live)
        self.assertIn('textContent="Nothing heard since "', live)
        self.assertNotIn("data-heard=", self.page())          # a fixed now (an example) keeps its text as rendered

    def test_an_amend_asks_for_the_new_grant_line(self):
        self.charter.write_text(self.charter.read_text(encoding="utf-8") + "\nAmended.\n", encoding="utf-8")
        git(self.root, "commit", "-q", "-am", "amend")
        new = git(self.root, "log", "-1", "--format=%h")
        self.ev("amend", "--commit", new)
        h = self.page()
        self.assertIn("<span>Waiting for your answer</span>", h)
        self.assertIn("Your new grant line", h)
        self.assertIn("In the Superintendent bot, answer its question in the chat with <code>go</code> instead.", h)
        self.assertIn(f"/goal commission: foreman/commissions/shop/COMMISSION-CHARTER-shop.md @ {new}, until done or stopped", h)
        self.assertIn("Your plan: unchanged since you approved it", h)
        self.ev("grant")
        self.assertNotIn("Your new grant line", self.page())

    def test_the_board_tool_points_the_board_at_the_commission(self):
        b = board(goal_tags=False)
        b["project"].pop("commission")
        self.bpath.write_text(json.dumps(b), encoding="utf-8")
        run = lambda *a: render_board.main(["render_board.py", str(self.bpath), *a])
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(io.StringIO()):
            self.assertEqual(run("commission", "--path", "../../commissions/shop/COMMISSION.json"), 0)
            self.assertEqual(run("serves", "03", "--goals", "2"), 0)
            with self.assertRaises(render_board.Usage):
                run("serves", "03", "--goals", "two")
        d = json.loads(self.bpath.read_text(encoding="utf-8"))
        self.assertEqual((d["project"]["commission"], next(j for j in d["jobs"] if j["id"] == "03")["serves"]),
                         ("../../commissions/shop/COMMISSION.json", [2]))
        self.assertIn('id="superintendent-detail"', (self.bdir / "board.html").read_text(encoding="utf-8"))
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(run("commission", "--clear"), 0)
        self.assertNotIn("commission", json.loads(self.bpath.read_text(encoding="utf-8"))["project"])

    def test_goal_ids_on_a_job_are_clean_and_the_path_stays_relative(self):
        run = lambda *a: render_board.main(["render_board.py", str(self.bpath), *a])
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(run("serves", "05", "--goals", "1,1"), 0)
            for bad in (("serves", "05", "--goals", "0,-3"), ("commission", "--path", "C:/x/COMMISSION.json"), ("commission", "--path", "/x/C.json")):
                with self.assertRaises(render_board.Usage):
                    run(*bad)
        d = json.loads(self.bpath.read_text(encoding="utf-8"))
        self.assertEqual(next(j for j in d["jobs"] if j["id"] == "05")["serves"], [1])
        self.assertNotIn("all goals", (self.bdir / "board.html").read_text(encoding="utf-8").split("05")[1][:400])

    def test_a_goal_the_commission_lacks_is_refused_and_an_old_one_is_named(self):
        run = lambda *a: render_board.main(["render_board.py", str(self.bpath), *a])
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            with self.assertRaisesRegex(render_board.Usage, "no such goal"):
                run("serves", "05", "--goals", "1,9")
        self.assertNotEqual(next(j for j in json.loads(self.bpath.read_text(encoding="utf-8"))["jobs"] if j["id"] == "05").get("serves"), [1, 9])
        next(j for j in self.board["jobs"] if j["id"] == "05")["serves"] = [9]   # set before the goal list changed, or by hand
        self.assertIn("goal 9 (not in the commission)", self.page())
        b = json.loads(self.bpath.read_text(encoding="utf-8"))
        next(j for j in b["jobs"] if j["id"] == "05")["serves"] = [9]
        self.bpath.write_text(json.dumps(b), encoding="utf-8")
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(run("serves", "03", "--goals", "2"), 0)   # another job's event is not blocked by it

    def test_a_malformed_amend_is_an_error_row(self):
        d = json.loads(self.cfile.read_text(encoding="utf-8"))
        for bad, says in ((True, "amend is not an object"), ({"x": 1}, "names no commit")):
            d["amend"] = bad
            self.cfile.write_text(json.dumps(d), encoding="utf-8")
            self.assertIn(says, self.page())

    def test_the_board_validator_checks_the_new_fields(self):
        b = board()
        b["jobs"][0]["serves"] = ["one"]
        with self.assertRaises(render_board.SpineError):
            render_board.validate(b)
        b = board()
        b["project"]["commission"] = ""
        with self.assertRaises(render_board.SpineError):
            render_board.validate(b)

    def test_budgets_and_health_are_shown_from_the_data(self):
        self.ev("spend", "extras", "--spent", "12.40", "--reserved", "3.00")
        self.ev("drift", "--job", "03", "--text", "an order noted as sent when it was only prepared")
        h = self.page()
        self.assertIn('<span class="pct">39%</span>', h)
        self.assertIn("$12.40 spent + $3 reserved, of $40 · checks with you at 50%", h)
        self.assertIn("Memory slips caught <b>1</b>: job 03, an order noted as sent when it was only prepared", h)

    def test_a_budget_of_zero_reads_as_none(self):
        self.ev("amend", "--commit", "9e8d7c6")
        self.ev("budget", "extras", "--limit", "0")
        h = self.page()
        self.assertIn('<span class="pct">none</span><span class="n">Nothing may be spent here: it stops and asks you first</span>', h)


if __name__ == "__main__":
    unittest.main(verbosity=1)
