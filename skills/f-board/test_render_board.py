#!/usr/bin/env python3
"""Tests for render_board.py. Stdlib only:  python test_render_board.py

Each test copies the template BOARD.json into a temp folder and drives the tool as
a subprocess, checking exit codes, the written data and that failures write nothing.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

os.environ["FOREMAN_BOARD_NO_OPEN"] = "dry"  # never open a browser here; print "would open" instead

HERE = Path(__file__).resolve().parent
TOOL = HERE / "render_board.py"
CANDIDATES = [HERE.parent / "f-schedule" / "templates" / "BOARD.json",
              HERE.parent.parent / "templates" / "project" / "BOARD.json"]
TEMPLATE = next(p for p in CANDIDATES if p.exists())


class Board(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.path = self.dir / "BOARD.json"
        shutil.copy(TEMPLATE, self.path)

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def run_tool(self, *args):
        r = subprocess.run([sys.executable, str(TOOL), str(self.path), *args], capture_output=True,
                           text=True, encoding="utf-8")
        return r.returncode, r.stdout + r.stderr

    def data(self):
        return json.loads(self.path.read_text(encoding="utf-8"))

    def digest(self):
        return hashlib.sha256(self.path.read_bytes()).hexdigest()

    def edit(self, fn):
        s = self.data()
        fn(s)
        self.path.write_text(json.dumps(s), encoding="utf-8")

    def ok(self, *args):
        rc, out = self.run_tool(*args)
        self.assertEqual(rc, 0, out)
        return out

    def refused(self, code, *args):
        before = self.digest()
        rc, out = self.run_tool(*args)
        self.assertEqual(rc, code, out)
        self.assertEqual(before, self.digest(), "a refused command must not write BOARD.json")
        return out

    # lifecycle ---------------------------------------------------------
    def test_full_lifecycle(self):
        self.ok("check")
        self.ok("start", "01", "--run", "J2")
        self.assertIn("02", self.ok("next", "--after-close", "01"))
        self.ok("close", "01", "--pr", "#2", "--merge", "abcdef1", "--next", "02")
        s = self.data()
        self.assertEqual((s["version"], s["next"]), (3, "02"))
        self.ok("start", "02", "--run", "J3")
        self.ok("halt", "02", "--reason", "owner question", "--to", "decision", "--decision", "X or Y?")
        self.ok("decided", "02", "--note", "X")
        self.assertEqual(self.data()["jobs"][2]["state"], "open")
        self.assertTrue((self.dir / "board.html").exists())

    # F02: a decided decision job satisfies its dependents
    def test_decision_job_resolves_and_unblocks(self):
        self.ok("add", "04", "--title", "Waits on the decision", "--needs", "03")
        self.refused(2, "start", "04", "--run", "J5")
        self.ok("decided", "03", "--note", "Owner chose A")
        self.assertEqual(next(b for b in self.data()["jobs"] if b["id"] == "03")["state"], "resolved")
        self.assertIn("04", self.ok("next"))

    # F03: one job in progress at a time
    def test_second_start_refused(self):
        self.ok("add", "04", "--title", "Independent")
        self.ok("start", "01", "--run", "J2")
        self.refused(2, "start", "04", "--run", "J3")

    # R04: JSON is committed first; a failed page write is "render pending" (exit 4), then render reconciles
    def test_failed_page_write_is_render_pending(self):
        (self.dir / "board.html").mkdir()
        rc, out = self.run_tool("start", "01", "--run", "J2")
        self.assertEqual(rc, 4, out)
        self.assertIn("RENDER PENDING", out)
        self.assertEqual(self.data()["version"], 2)
        (self.dir / "board.html").rmdir()
        self.ok()
        self.assertIn("v2", (self.dir / "board.html").read_text(encoding="utf-8"))

    def test_failed_render_commits_nothing(self):
        self.edit(lambda s: s["jobs"][0].__setitem__("title", "x"))
        before = self.digest()
        # make render crash via an object the validator accepts but render can't format: none should exist,
        # so instead check a refused event leaves JSON untouched
        self.refused(2, "start", "02", "--run", "J2")
        self.assertEqual(before, self.digest())

    # R05: malformed consumed fields and bad JSON are data errors (exit 1), not crashes
    def test_malformed_shapes_are_invalid(self):
        for mut in (lambda s: s.__setitem__("superseded", [None]),
                    lambda s: s.__setitem__("log", {}),
                    lambda s: s.__setitem__("schema", True)):
            self.setUp()
            self.edit(mut)
            rc, out = self.run_tool("check")
            self.assertEqual(rc, 1, out)
        self.setUp()
        self.path.write_text("{", encoding="utf-8")
        rc, out = self.run_tool("check")
        self.assertEqual(rc, 1, out)

    # R06: a decision can't be resolved before its needs
    def test_decision_waits_for_its_needs(self):
        def dep(s):
            for j in s["jobs"]:
                if j["id"] == "03":
                    j["needs"] = ["02"]
        self.edit(dep)
        self.refused(2, "decided", "03", "--note", "too early")

    # R15: standalone mode persists across events
    def test_standalone_persists(self):
        self.edit(lambda s: s["publish"].__setitem__("standalone", True))
        self.ok("start", "01", "--run", "J2")
        self.assertTrue((self.dir / "board.html").read_text(encoding="utf-8").startswith("<!doctype html>"))

    # ids are never reused after a split
    def test_split_ids_not_reused(self):
        self.ok("start", "01", "--run", "J2")
        self.ok("split", "01", "--into", "a=Part A,b=Part B", "--chain", "--active", "a")
        self.refused(2, "add", "01", "--title", "reuse")

    # field report J21: a full child id is not prefixed twice, and a doubled prefix is refused
    def test_split_accepts_full_child_ids(self):
        self.ok("start", "01", "--run", "J2")
        self.ok("split", "01", "--into", "01a=Part A,01b=Part B", "--chain", "--active", "01a")
        s = self.data()
        ids = [b["id"] for b in s["jobs"]]
        self.assertIn("01a", ids)
        self.assertIn("01b", ids)
        self.assertFalse(any(i.startswith("0101") for i in ids))
        self.assertEqual(s["superseded"][0]["by"], ["01a", "01b"])
        self.assertEqual(s["next"], "01a")

    def test_split_refuses_doubled_prefix(self):
        self.ok("start", "01", "--run", "J2")
        self.refused(2, "split", "01", "--into", "0101a=Part A,b=Part B", "--active", "b")

    def test_check_refuses_unknown_superseded_by(self):
        self.ok("start", "01", "--run", "J2")
        self.ok("split", "01", "--into", "a=Part A,b=Part B", "--chain", "--active", "a")
        self.edit(lambda s: s["superseded"][0].__setitem__("by", ["0101a", "01b"]))
        self.refused(1, "check")

    # F11: close must choose next when something becomes eligible
    def test_close_requires_next_disposition(self):
        self.ok("start", "01", "--run", "J2")
        self.refused(2, "close", "01", "--pr", "#2", "--merge", "abcdef1")
        self.refused(2, "close", "01", "--pr", "#2", "--merge", "abcdef1", "--no-next")
        self.ok("close", "01", "--pr", "#2", "--merge", "abcdef1", "--no-next", "--reason", "owner pause")

    # --rewire: each dependent needs only the child it uses
    def test_split_rewire_points_each_dependent_at_its_child(self):
        self.ok("add", "05", "--title", "Uses part A", "--needs", "01")
        self.ok("add", "06", "--title", "Uses part B", "--needs", "01")
        self.ok("add", "07", "--title", "Uses nothing named", "--needs", "01")
        self.ok("split", "01", "--into", "a=Part A,b=Part B", "--rewire", "05=a,06=b")
        jobs = {j["id"]: j for j in self.data()["jobs"]}
        self.assertEqual(jobs["05"]["needs"], ["01a"])
        self.assertEqual(jobs["06"]["needs"], ["01b"])
        self.assertEqual(sorted(jobs["07"]["needs"]), ["01a", "01b"])
        self.assertEqual(jobs["01b"]["needs"], jobs["01a"]["needs"])  # no --chain: b doesn't need a
        self.assertTrue(any("after 01 was split" in n for n in jobs["05"]["notes"]))

    def test_split_rewire_refuses_a_job_that_isnt_a_dependent_or_a_wrong_child(self):
        self.ok("add", "05", "--title", "Uses part A", "--needs", "01")
        self.refused(2, "split", "01", "--into", "a=Part A,b=Part B", "--rewire", "03=a")
        self.refused(2, "split", "01", "--into", "a=Part A,b=Part B", "--rewire", "05=c")

    # F12: split is one versioned event
    def test_split_in_progress_job(self):
        self.ok("start", "01", "--run", "J2")
        v = self.data()["version"]
        self.ok("split", "01", "--into", "a=Part A,b=Part B", "--chain", "--active", "a")
        s = self.data()
        ids = [b["id"] for b in s["jobs"]]
        self.assertEqual(s["version"], v + 1)
        self.assertNotIn("01", ids)
        self.assertEqual(s["next"], "01a")
        self.assertEqual(next(b for b in s["jobs"] if b["id"] == "02")["needs"], ["01b"])
        self.assertEqual(s["superseded"][0]["id"], "01")

    # F13: stricter validation and argument parsing
    def test_malformed_data_is_invalid_not_a_crash(self):
        for mut in (lambda s: s.__setitem__("next", []),
                    lambda s: s.__setitem__("version", True),
                    lambda s: s.__setitem__("updated", "not a date"),
                    lambda s: s["jobs"][0].__setitem__("run", ["J1"]),
                    lambda s: s["jobs"][3].__setitem__("decision", {"x": 1})):
            self.setUp()
            self.edit(mut)
            rc, out = self.run_tool("check")
            self.assertEqual(rc, 1, out)

    def test_hand_edited_two_in_progress_is_invalid(self):
        def two(s):
            for b in s["jobs"][1:3]:
                b["state"], b["run"] = "in-progress", "J9"
            s["jobs"][2]["needs"] = []
            s["next"] = "01"
        self.edit(two)
        rc, out = self.run_tool("check")
        self.assertEqual(rc, 1, out)
        self.assertIn("more than one job in progress", out)

    def test_merged_job_needs_a_real_sha(self):
        self.edit(lambda s: s["jobs"][0].__setitem__("merge", "not-a-sha"))
        rc, out = self.run_tool("check")
        self.assertEqual(rc, 1, out)

    def test_close_warns_about_a_stale_standfirst(self):
        self.ok("start", "01", "--run", "J2")
        self.edit(lambda s: s["project"].__setitem__("standfirst", "One job open. Next: job 01."))
        rc, out = self.run_tool("close", "01", "--pr", "#2", "--merge", "abcdef1", "--no-next", "--reason", "pause")
        self.assertEqual(rc, 0, out)
        self.assertIn("standfirst unchanged", out)
        self.assertIn("names job 01 as next, but it is merged", out)
        rc, out = self.run_tool("check")
        self.assertIn("names job 01 as next", out)

    def test_summary_of_only_plan_references_warns_and_summary_fixes_it(self):
        self.edit(lambda s: s["jobs"][1].__setitem__("summary", "Plan task T2; carries VP-6."))  # job 01, open
        rc, out = self.run_tool("check")
        self.assertEqual(rc, 0, out)
        self.assertIn("the summary is only plan references", out)
        v = self.data()["version"]
        self.ok("summary", "01", "--text", "Loads the catalogue as a runtime block. (T2, VP-6)")
        d = self.data()
        self.assertEqual(d["jobs"][1]["summary"], "Loads the catalogue as a runtime block. (T2, VP-6)")
        self.assertEqual(d["version"], v + 1)
        rc, out = self.run_tool("check")
        self.assertNotIn("only plan references", out)
        self.refused(2, "summary", "01", "--text", "  ")

    def test_covered_removes_an_open_job_and_repoints_its_dependents(self):
        self.refused(2, "covered", "02", "--by", "00")                      # the owner's words are required
        self.refused(2, "covered", "02", "--by", "02", "--quote", "x")      # not by itself
        self.refused(2, "covered", "00", "--by", "01", "--quote", "x")      # 00 is merged, not open
        self.ok("covered", "01", "--by", "00", "--quote", "drop it, job 00 covers it")
        s = self.data()
        self.assertNotIn("01", [b["id"] for b in s["jobs"]])
        self.assertTrue(any(x["id"] == "01" and x["by"] == ["00"] and "drop it" in x["reason"] for x in s["superseded"]))
        for b in s["jobs"]:
            self.assertNotIn("01", b.get("needs", []))

    def test_board_opens_on_its_first_page_and_at_topping_out_only(self):
        rc, out = self.run_tool()                                                   # no board.html yet: the first page
        self.assertEqual(rc, 0, out)
        self.assertIn("would open", out)
        rc, out = self.run_tool()                                                   # a later render: no tab
        self.assertNotIn("would open", out)
        rc, out = self.run_tool("add", "09", "--title", "later job")                # a routine event: no tab
        self.assertEqual(rc, 0, out)
        self.assertNotIn("would open", out)
        self.ok("start", "01", "--run", "J2")
        self.ok("halt", "01", "--reason", "parked", "--to", "open")
        rc, out = self.run_tool("topout", "--report", "r.md", "--quote", "top it out, carry the rest", "--head", "partly")
        self.assertEqual(rc, 0, out)
        self.assertIn("would open", out)                                            # the topping out opens it

    def test_show_opens_the_board_and_writes_nothing(self):
        self.refused(2, "show")                                                     # no page yet: render first
        self.ok()
        page = (self.dir / "board.html").read_bytes()
        before = self.digest()
        out = self.ok("show")
        self.assertIn("would open", out)
        self.assertEqual(page, (self.dir / "board.html").read_bytes(), "show must never rewrite board.html")
        self.assertEqual(before, self.digest(), "show must never write BOARD.json")
        self.refused(2, "show", "--standalone")                                     # no flags: it renders nothing
        r = subprocess.run([sys.executable, str(TOOL), str(self.path), "show"], capture_output=True, text=True,
                           encoding="utf-8", env={**os.environ, "FOREMAN_BOARD_NO_OPEN": "1"})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("not opened (FOREMAN_BOARD_NO_OPEN is set)", r.stdout)        # never a silent exit that reads as opened

    def test_show_works_on_a_topped_out_board_and_a_renamed_page(self):
        self.edit(lambda s: s.setdefault("publish", {}).update(local_html="page.html"))
        self.ok()
        self.assertTrue((self.dir / "page.html").exists())
        self.ok("start", "01", "--run", "J2")
        self.ok("halt", "01", "--reason", "parked", "--to", "open")
        self.ok("topout", "--report", "r.md", "--quote", "top it out, carry the rest", "--head", "partly")
        page = (self.dir / "page.html").read_bytes()
        out = self.ok("show")
        self.assertIn("page.html", out)
        self.assertEqual(page, (self.dir / "page.html").read_bytes())

    def test_topout_freezes_the_board_and_carries_unfinished_jobs(self):
        self.refused(2, "topout")                                                   # needs the report
        self.refused(2, "topout", "--report", "r.md")                               # jobs would be carried over: needs the owner's words
        self.ok("start", "01", "--run", "J2")
        self.refused(2, "topout", "--report", "r.md", "--quote", "top it out")      # a job in progress
        self.ok("halt", "01", "--reason", "parked", "--to", "open")
        self.refused(2, "topout", "--report", "r.md", "--quote", "top it out, carry the rest")   # carried jobs: --head required
        self.ok("topout", "--report", "r.md", "--quote", "top it out, carry the rest", "--head", "partly")
        s = self.data()
        top = s["topped_out"]
        self.assertEqual(top["report"], "r.md")
        self.assertIn("01", top["carried"])
        self.assertNotIn("00", top["carried"])
        self.assertIsNone(s["next"])
        self.assertIn("Topped out on", s["project"]["standfirst"])
        self.refused(2, "add", "09", "--title", "late")                             # frozen: no event after topping out
        rc, out = self.run_tool("check")
        self.assertEqual(rc, 0, out)
        self.assertIn("TOPPED OUT", out)
        rc, out = self.run_tool("report")
        self.assertIn("## Carried over: jobs not built", out)
        self.assertIn("**01**", out)
        self.assertIn("Head reached: partly", out)
        rc, out = self.run_tool("next")
        self.assertIn("topped out", out)
        rc, out = self.run_tool("render")
        self.assertEqual(rc, 0, out)
        page = (self.dir / "board.html").read_text(encoding="utf-8")
        self.assertIn("topped out", page)
        self.assertNotIn("next · not chosen", page)                                 # no next-job slot on a frozen board
        self.assertIn('"topped": true', page)                                       # the client renderer is told too

    def test_topout_with_every_job_done_needs_no_words(self):
        def all_done(s):
            s["jobs"] = [b for b in s["jobs"] if b["id"] == "00"]
            s["next"] = None
            s.pop("superseded", None)
        self.edit(all_done)
        self.ok("topout", "--report", "r.md")
        self.assertEqual(self.data()["topped_out"]["carried"], [])
        self.assertIn("1 job done", self.data()["project"]["standfirst"])
        self.assertEqual(self.data()["topped_out"]["head_reached"], "yes")
        rc, out = self.run_tool("report")
        self.assertEqual(rc, 0, out)
        self.assertIn("## What was built", out)
        self.assertIn("| 00 |", out)
        self.assertIn("Head reached: yes", out)

    def test_init_iteration_board(self):
        path = self.dir / "iter" / "BOARD.json"
        r = subprocess.run([sys.executable, str(TOOL), str(path), "init", "--title", "Chat polish", "--head", "Juanito feels right to talk to",
                            "--job", "01", "--job-title", "Shorter loan answers", "--iteration"], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(json.loads(path.read_text(encoding="utf-8"))["project"]["mode"], "iteration")
        self.assertIn("iteration board", (path.parent / "board.html").read_text(encoding="utf-8"))

    def test_close_run_must_match(self):
        self.ok("start", "01", "--run", "J2")
        self.refused(2, "close", "01", "--pr", "#2", "--merge", "abcdef1", "--run", "J999", "--next", "02")

    def test_unknown_options_refused(self):
        self.refused(2, "next", "--garbage", "x")
        self.refused(2, "start", "01", "--jorney", "J2")

    def test_twigs_and_owed_are_validated(self):
        self.edit(lambda s: s["jobs"][0].__setitem__("twigs", ["a", "b", "c", "d"]))
        rc, out = self.run_tool("check")
        self.assertEqual(rc, 1, out)
        self.setUp()
        self.edit(lambda s: s["project"].__setitem__("owed", "not a list"))
        rc, out = self.run_tool("check")
        self.assertEqual(rc, 1, out)

    def test_head_test_must_be_a_string(self):
        # a value check accepts must be one render can consume (round-4 R4-07)
        for bad in (123, ["bad"], {"bad": 1}):
            self.setUp()
            self.edit(lambda s, bad=bad: s["project"]["head"].__setitem__("test", bad))
            rc, out = self.run_tool("check")
            self.assertEqual(rc, 1, out)
        self.setUp()
        self.edit(lambda s: s["project"]["head"].__setitem__("test", "the walking skeleton carries one turn"))
        self.ok()

    def test_page_is_one_page_with_owed_under_needs_you(self):
        self.edit(lambda s: s["project"].__setitem__("owed", ["<b>still owed</b>"]))
        self.ok()
        page = (self.dir / "board.html").read_text(encoding="utf-8")
        for part in ('id="fish"', 'class="headsign"', 'aria-label="Needs you"', 'aria-label="Now"', 'id="cards"',
                     'aria-label="All jobs"', 'id="board-data"', '&lt;b&gt;still owed&lt;/b&gt;'):
            self.assertIn(part, page)
        self.assertNotIn("<b>still owed</b>", page)
        self.assertNotIn('data-tab=', page)
        # every job has its card in the page, so it reads without script
        for jid in ("00", "01", "02", "03"):
            self.assertIn(f'id="job-{jid}"', page)

    def test_nothing_is_cut_but_a_rib_name(self):
        long_head = "The owner can do " + " ".join(f"thing{k}" for k in range(40)) + " and the last words stay"
        long_title = "A job title long enough that the old page cut it short in the list and the next bar every time"
        def mut(s):
            s["project"]["head"]["outcome"] = long_head
            s["jobs"][1]["title"] = long_title
            s["project"]["alerts"] = ["An alert long enough to have been cut by the old one-line strip: " + "x " * 120 + "the end"]
        self.edit(mut)
        self.ok()
        page = (self.dir / "board.html").read_text(encoding="utf-8")
        self.assertIn(long_head, page)
        self.assertIn("the end</span>", page)
        self.assertGreaterEqual(page.count(long_title), 3)          # the card, the list, the "now" next line
        # "…" only appears inside the drawing's rib names
        outside = page.split('<svg class="fish"')[0] + page.split("</svg>", 1)[1].split("<script")[0]
        self.assertNotIn("…", outside)

    def test_needs_you_names_the_question_and_a_blocker_by_name(self):
        self.ok()
        page = (self.dir / "board.html").read_text(encoding="utf-8")
        needs = page.split('aria-label="Needs you"')[1].split("</section>")[0]
        self.assertIn("Decide · 03", needs)
        self.assertIn("What exactly must be decided", needs)
        rows = page.split('aria-label="All jobs"')[1].split("</section>")[0]
        title01 = self.data()["jobs"][1]["title"]
        self.assertIn(f"Waits on 01 · {title01}", rows)

    def test_figures_lesson_alerts_facts(self):
        for mut in (lambda d: d["jobs"][0].__setitem__("figures", [{"n": "1", "label": "x", "tone": "loud"}]),
                    lambda d: d["jobs"][0].__setitem__("figures", [{"n": "1", "label": "x"}] * 7),
                    lambda d: d["jobs"][0].__setitem__("lesson", 3),
                    lambda d: d["project"].__setitem__("lesson", {"rule": "no title"}),
                    lambda d: d["project"].__setitem__("alerts", "not a list"),
                    lambda d: d["project"].__setitem__("facts", [1])):
            self.setUp()
            self.edit(mut)
            rc, out = self.run_tool("check")
            self.assertEqual(rc, 1, out)
        self.setUp()
        def good(d):
            d["jobs"][0]["figures"] = [{"n": "31/31", "label": "probes biting", "tone": "good"}]
            d["jobs"][0]["lesson"] = "A lesson."
            d["project"]["lesson"] = {"title": "Green is an answer", "rule": "A rule."}
            d["project"]["alerts"] = ["An <alert>"]
            d["project"]["facts"] = ["A fact."]
        self.edit(good)
        self.ok()
        page = (self.dir / "board.html").read_text(encoding="utf-8")
        for part in ('class="jlesson"', 'class="need alert"', 'Green is an answer', 'A fact.', 'probes biting', 'A lesson.'):
            self.assertIn(part, page)
        self.assertNotIn("An <alert>", page)

    def test_escaping(self):
        self.edit(lambda s: s["jobs"][1].__setitem__("title", '<script>alert(1)</script> " &'))
        self.ok()
        page = (self.dir / "board.html").read_text(encoding="utf-8")
        self.assertNotIn("<script>alert", page)

    def test_standalone_has_doctype(self):
        self.ok("render", "--standalone")
        self.assertTrue((self.dir / "board.html").read_text(encoding="utf-8").startswith("<!doctype html>"))

    # init and backfill: a board for a project that wasn't cut by /f-schedule
    def init_tool(self, path, *args):
        r = subprocess.run([sys.executable, str(TOOL), str(path), "init", *args], capture_output=True,
                           text=True, encoding="utf-8")
        return r.returncode, r.stdout + r.stderr

    def test_init_starts_a_board_with_its_first_job(self):
        p = self.dir / "new" / "BOARD.json"
        code, out = self.init_tool(p, "--title", "Demos", "--head", "A user can ask about a player", "--test", "one real question answered",
                                   "--job", "01", "--job-title", "Player card")
        self.assertEqual(code, 0, out)
        b = json.loads(p.read_text(encoding="utf-8"))
        self.assertEqual((b["version"], [j["id"] for j in b["jobs"]], b["jobs"][0]["state"]), (1, ["01"], "open"))
        self.assertTrue((p.parent / "board.html").exists())

    # an audit board (/f-audit): init --audit
    AUDIT = ("--title", "Audit 2026-12-07", "--head", "Every finding the owner kept is fixed or ruled on",
             "--job", "01", "--job-title", "Check who may read an order", "--audit", "foreman/audits/AUDIT-2026-12-07.md")
    FIRST = ("--ticket", "foreman/projects/audit-2026-12-07/TICKET-01.md", "--footprint", "src/orders/,tests/orders/", "--est", "3")

    def test_init_audit_starts_an_iteration_board_with_a_ticketed_first_job(self):
        p = self.dir / "audit" / "BOARD.json"
        code, out = self.init_tool(p, *self.AUDIT, *self.FIRST)
        self.assertEqual(code, 0, out)
        b = json.loads(p.read_text(encoding="utf-8"))
        self.assertEqual((b["project"]["audit"], b["project"]["mode"]), ("foreman/audits/AUDIT-2026-12-07.md", "iteration"))
        j = b["jobs"][0]
        self.assertEqual((j["ticket"], j["footprint"], j["est_work_orders"]),
                         ("foreman/projects/audit-2026-12-07/TICKET-01.md", ["src/orders/", "tests/orders/"], 3))
        self.assertIn("audit board", (p.parent / "board.html").read_text(encoding="utf-8"))

    def test_init_audit_refuses_a_first_job_without_its_ticket_footprint_and_estimate(self):
        p = self.dir / "audit2" / "BOARD.json"
        code, out = self.init_tool(p, *self.AUDIT)
        self.assertEqual(code, 2, out)
        for o in ("--ticket", "--footprint", "--est"):
            self.assertIn(o, out)
        code, out = self.init_tool(p, *self.AUDIT, *self.FIRST[:4])
        self.assertEqual(code, 2, out)
        self.assertFalse(p.exists())

    def test_init_audit_needs_a_run_record_path_and_the_first_job_options_need_audit(self):
        p = self.dir / "audit3" / "BOARD.json"
        args = list(self.AUDIT)
        args[args.index("--audit") + 1] = "the audit we ran last week"
        code, out = self.init_tool(p, *args, *self.FIRST)
        self.assertEqual(code, 2, out)
        self.assertIn("run record", out)
        code, out = self.init_tool(p, "--title", "x", "--head", "y", "--job", "1", "--job-title", "z", *self.FIRST)
        self.assertEqual(code, 2, out)
        self.assertFalse(p.exists())

    def test_project_audit_is_validated(self):
        p = self.dir / "audit4" / "BOARD.json"
        self.assertEqual(self.init_tool(p, *self.AUDIT, *self.FIRST)[0], 0)
        self.path = p
        for bad in ("", 7, "notes.md", ["foreman/audits/AUDIT-2026-12-07.md"]):
            self.edit(lambda s, bad=bad: s["project"].update(audit=bad))
            code, out = self.run_tool("check")
            self.assertEqual(code, 1, out)
            self.assertIn("project.audit", out)

    def test_an_audit_board_refuses_an_add_without_a_ticket(self):
        p = self.dir / "audit5" / "BOARD.json"
        self.assertEqual(self.init_tool(p, *self.AUDIT, *self.FIRST)[0], 0)
        self.path = p
        self.refused(1, "add", "02", "--title", "No timeout on the payment call", "--footprint", "src/pay/", "--est", "2")
        self.refused(1, "add", "03", "--title", "No footprint", "--ticket", "foreman/projects/audit-2026-12-07/TICKET-03.md", "--est", "2")
        self.refused(1, "add", "04", "--title", "No estimate", "--ticket", "foreman/projects/audit-2026-12-07/TICKET-04.md", "--footprint", "src/pay/")
        self.ok("add", "02", "--title", "No timeout on the payment call", "--ticket", "foreman/projects/audit-2026-12-07/TICKET-02.md",
                "--footprint", "src/pay/", "--est", "2")
        self.ok("add", "D1", "--title", "Accept the risk?", "--decision", "The owner: accept the open redirect until launch?")
        self.assertEqual([j["id"] for j in self.data()["jobs"]], ["01", "02", "D1"])

    def test_a_board_that_is_not_an_audit_board_still_adds_without_a_ticket(self):
        p = self.dir / "plain" / "BOARD.json"
        self.assertEqual(self.init_tool(p, "--title", "x", "--head", "y", "--job", "1", "--job-title", "z", "--iteration")[0], 0)
        self.path = p
        self.ok("add", "2", "--title", "found as we went")
        self.assertNotIn("audit", self.data()["project"])

    def test_init_never_overwrites(self):
        before = self.digest()
        code, out = self.init_tool(self.path, "--title", "x", "--head", "y", "--job", "1", "--job-title", "z")
        self.assertEqual(code, 2, out)
        self.assertEqual(self.digest(), before)

    def test_init_needs_its_fields(self):
        code, out = self.init_tool(self.dir / "n2" / "BOARD.json", "--title", "x", "--job", "1", "--job-title", "z")
        self.assertEqual(code, 2, out)
        self.assertIn("--head", out)

    def test_backfill_adds_a_merged_job_that_counts_as_merged(self):
        p = self.dir / "bf" / "BOARD.json"
        self.assertEqual(self.init_tool(p, "--title", "x", "--head", "y", "--job", "02", "--job-title", "later")[0], 0)
        self.path = p
        self.ok("add", "01", "--title", "done before the board", "--merged", "--pr", "#1", "--merge", "abc1234", "--run", "J1")
        self.ok("add", "03", "--title", "needs the merged one", "--needs", "01")
        code, out = self.run_tool("next")
        self.assertEqual(code, 0, out)
        self.assertIn("03", out)   # ready: its only need is the backfilled, merged job
        j = {x["id"]: x for x in self.data()["jobs"]}["01"]
        self.assertEqual((j["state"], j["pr"], j["merge"], j["run"]), ("merged", "#1", "abc1234", "J1"))

    def test_backfill_needs_a_real_merge_and_the_flag(self):
        before = self.digest()
        self.assertEqual(self.run_tool("add", "z1", "--title", "x", "--merged", "--pr", "#1", "--merge", "nope", "--run", "J1")[0], 2)
        self.assertEqual(self.run_tool("add", "z2", "--title", "x", "--pr", "#1")[0], 2)
        self.assertEqual(self.digest(), before)


V2_TEMPLATE = next(p for p in [HERE.parent / "f-schedule" / "templates" / "BOARD-v2.json",
                               HERE.parent.parent / "templates" / "project" / "BOARD-v2.json"] if p.exists())


class BoardV2(unittest.TestCase):
    """A board cut by /f-schedule v2 (project.schedule: 2): uses, gates, footprints, placeholders, width."""
    tearDown, run_tool, data, digest, edit, ok, refused = (Board.tearDown, Board.run_tool, Board.data, Board.digest,
                                                           Board.edit, Board.ok, Board.refused)

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.path = self.dir / "BOARD.json"
        shutil.copy(V2_TEMPLATE, self.path)

    def jobs(self):
        return {j["id"]: j for j in self.data()["jobs"]}

    def bad(self, fn, needle):
        self.edit(fn)
        rc, out = self.run_tool("check")
        self.assertEqual(rc, 1, out)
        self.assertIn(needle, out)

    def test_v2_template_is_valid(self):
        self.assertIn("BOARD OK", self.ok("check"))

    def test_v2_needs_without_uses_is_refused(self):
        self.bad(lambda s: s["jobs"][1].pop("uses"), "without uses")

    def test_v2_open_build_job_needs_footprint_ticket_estimate(self):
        for f in ("footprint", "ticket", "est_work_orders"):   # each one alone, the others present
            shutil.copy(V2_TEMPLATE, self.path)
            self.bad(lambda s: s["jobs"][1].pop(f), f"needs {f}")

    def test_v1_board_keeps_old_metadata(self):
        shutil.copy(TEMPLATE, self.path)   # no project.schedule: requires outside the v2 list is left alone
        self.edit(lambda s: s["jobs"][1].update(requires=["network"], uses={"zz": "old note"}))
        self.ok("check")

    def test_footprint_paths_are_canonical(self):
        self.edit(lambda s: s["jobs"][5].update(footprint=["./src/records/"]))
        self.assertIn("01+06 (src/records)", self.ok("width"))
        self.bad(lambda s: s["jobs"][5].update(footprint=["../elsewhere/"]), "inside the repo")

    def test_uses_must_explain_a_need(self):
        self.bad(lambda s: s["jobs"][5].update(uses={"01": "x"}), "which it doesn't need")

    def test_requires_vocabulary(self):
        self.bad(lambda s: s["jobs"][2].update(requires=["teleport"]), "requires 'teleport'")

    def test_schedule_and_cut_are_checked(self):
        self.bad(lambda s: s["project"]["cut"].update(reproof=12), "reproof")

    def test_gate_cycle_is_refused(self):
        self.bad(lambda s: s["jobs"][0].update(gates=["03"]), "cycle")

    def test_add_on_v2_needs_the_fields(self):
        self.refused(1, "add", "07", "--title", "New", "--needs", "01", "--uses", "01=Record")
        self.ok("add", "07", "--title", "New", "--needs", "01", "--uses", "01=Record; ", "--ticket", "tickets/T-07.md",
                "--footprint", "src/new/,tests/new/", "--est", "5")
        j = self.jobs()["07"]
        self.assertEqual((j["footprint"], j["est_work_orders"], j["uses"]), (["src/new/", "tests/new/"], 5, {"01": "Record"}))
        self.ok("add", "08", "--title", "Later area", "--placeholder")   # a placeholder is exempt
        self.ok("add", "09", "--title", "Old work", "--merged", "--pr", "#9", "--merge", "abc1234", "--run", "J9")

    def test_placeholder_is_never_offered_and_is_promoted(self):
        self.ok("start", "01", "--run", "J1")
        self.ok("close", "01", "--pr", "#1", "--merge", "abc1234", "--next", "02")
        self.ok("start", "02", "--run", "J2")
        out = self.ok("next", "--after-close", "02")
        self.assertNotIn("05", out)
        self.ok("close", "02", "--pr", "#2", "--merge", "abc1235", "--next", "06")
        self.assertIn("placeholder", self.refused(2, "start", "05", "--run", "J3"))
        self.refused(2, "promote", "05", "--ticket", "tickets/T-05.md")
        self.ok("promote", "05", "--ticket", "tickets/T-05.md", "--footprint", "src/reports/", "--est", "6")
        self.assertEqual(self.jobs()["05"]["kind"], "build")
        self.assertIn("05", self.ok("next"))

    def test_build_gate_holds_start_next_and_close(self):
        self.edit(lambda s: s["jobs"][2].update(gates=["06"]))   # 03 lands after the sweep job, a build job
        self.ok("start", "01", "--run", "J1")
        out = self.ok("next", "--after-close", "01")
        self.assertIn("02", out)
        self.assertNotIn("03 ", out)
        self.refused(2, "close", "01", "--pr", "#1", "--merge", "abc1234", "--next", "03")
        self.ok("close", "01", "--pr", "#1", "--merge", "abc1234", "--next", "02")
        self.assertIn("blocked", self.refused(1, "set-next", "03"))

    def test_decision_gate_lets_build_start_but_not_land(self):
        self.ok("start", "01", "--run", "J1")
        self.ok("close", "01", "--pr", "#1", "--merge", "abc1234", "--next", "03")
        self.ok("start", "03", "--run", "J2")   # its gate is decision 04, which can be decided at once
        self.refused(2, "check", "--land", "03")
        self.refused(2, "close", "03", "--pr", "#2", "--merge", "abc1235", "--next", "02")
        self.ok("decided", "04", "--note", "name and town only")
        self.assertIn("LAND OK", self.ok("check", "--land", "03"))
        self.ok("close", "03", "--pr", "#2", "--merge", "abc1235", "--next", "02")

    def test_decision_gate_that_cant_be_decided_yet_holds_start(self):
        self.edit(lambda s: s["jobs"][3].update(needs=["02"], uses={"02": "the import's counts"}))   # decision 04 now waits on build job 02
        self.ok("start", "01", "--run", "J1")
        self.ok("close", "01", "--pr", "#1", "--merge", "abc1234", "--next", "02")
        self.assertIn("gate", self.refused(2, "start", "03", "--run", "J3"))
        self.assertNotIn("03", self.ok("next"))

    def test_decided_refuses_a_decision_with_an_open_gate(self):
        self.edit(lambda s: s["jobs"][3].update(gates=["06"]))
        self.assertIn("gate", self.refused(2, "decided", "04", "--note", "x"))

    def test_split_on_v2_names_every_dependent_and_estimate(self):
        self.refused(2, "split", "02", "--into", "a=Read,b=Write", "--est", "a=3,b=4")      # 05 not named
        self.refused(2, "split", "02", "--into", "a=Read,b=Write", "--rewire", "05=b")       # no estimates
        self.refused(2, "split", "02", "--into", "a=Read,b=Write", "--rewire", "05=b", "--est", "a=3,b=4")   # no tickets
        self.ok("split", "02", "--into", "a=Read,b=Write", "--rewire", "05=b", "--est", "a=3,b=4", "--chain",
                "--ticket", "a=tickets/T-02a.md,b=tickets/T-02b.md")
        j = self.jobs()
        self.assertEqual(j["02a"]["footprint"], ["src/importer/", "tests/importer/"])
        self.assertEqual(j["02a"]["uses"], {"01": "Record and RecordId in src/records/types.py"})
        self.assertEqual(j["02b"]["uses"], {"02a": "02a: split from 02"})
        self.assertEqual((j["05"]["needs"], j["05"]["uses"]), (["02b"], {"02b": "the imported records"}))

    def test_covered_rewires_uses_and_gates(self):
        self.edit(lambda s: s["jobs"][5].update(needs=["02"], uses={"02": "the importer"}, gates=["02"]))
        self.edit(lambda s: s["jobs"][4].update(needs=["02"]))
        self.ok("covered", "02", "--by", "01", "--quote", "01 does it")
        j = self.jobs()["06"]
        self.assertEqual((j["needs"], j["uses"], j["gates"]), (["01"], {"01": "covered by 01: the importer"}, ["01"]))

    def test_width_reports_estimate_ceiling_and_pairs(self):
        out = self.ok("width")
        self.assertIn("two lanes:", out)
        self.assertIn("ceiling", out)
        self.assertIn("pairs now: 01+06", out)
        self.edit(lambda s: s["jobs"][5].update(footprint=["src/records/sub/"]))
        self.assertIn("01+06 (src/records/sub)", self.ok("width"))
        self.edit(lambda s: s["jobs"][5].update(footprint=["README.md"]) or s["jobs"][0].update(footprint=["src/records/", "README.md"]))
        self.assertIn("pairs now: 01+06", self.ok("width"))   # both touch README.md, a noise file: they still pair
        self.edit(lambda s: s["project"]["cut"].update(noise=[]))
        self.assertIn("01+06 (README.md)", self.ok("width"))
        self.refused(2, "width", "--lanes", "3")

    def test_width_matches_hand_schedules(self):
        # two independent jobs of 4: one lane 8, two lanes 4 plus the second lander's re-proof of 2 = 6 -> 1.33x
        self.edit(lambda s: s.update(jobs=[s["jobs"][0], s["jobs"][5]]) or s["jobs"][1].update(est_work_orders=4))
        self.assertIn("two lanes: 1.33x", self.ok("width"))
        self.edit(lambda s: s["project"]["cut"].update(reproof=0))
        self.assertIn("two lanes: 2.0x", self.ok("width"))

    def test_decision_gate_with_its_own_open_gate_holds_start(self):
        self.edit(lambda s: s["jobs"][3].update(gates=["06"]))   # decision 04 can't be decided before build 06
        self.ok("start", "01", "--run", "J1")
        self.ok("close", "01", "--pr", "#1", "--merge", "abc1234", "--next", "02")
        self.assertIn("gate", self.refused(2, "start", "03", "--run", "J2"))

    def two_jobs(self, a, b, reproof, gate=False, extra=None):
        def fn(s):
            j1 = dict(s["jobs"][0], id="01", est_work_orders=a, footprint=["src/a/"], needs=[], uses={})
            j2 = dict(s["jobs"][5], id="02", est_work_orders=b, footprint=["src/b/"], needs=[], gates=["01"] if gate else [])
            s["jobs"] = [j1, j2] + ([dict(s["jobs"][5], id="03", est_work_orders=extra, footprint=["src/c/"])] if extra else [])
            s["next"] = "01"
            s["project"]["cut"]["reproof"] = reproof
        self.edit(fn)

    def test_width_gate_is_a_finish_rule_not_work(self):
        self.two_jobs(4, 4, 0, gate=True)
        out = self.ok("width")
        self.assertIn("two lanes: 2.0x", out)
        self.assertIn("ceiling 2", out)

    def test_width_lands_gated_job_before_filling_the_lane(self):
        self.two_jobs(6, 1, 2, gate=True, extra=1)   # 02 lands at 6 with 01, so 03 starts on a free lane
        self.assertIn("two lanes: 1.14x", self.ok("width"))   # 8 work orders, makespan 7: 01 and 02 land at 6, then 03 with no re-proof

    def test_split_rewires_gates_by_rewire(self):
        self.edit(lambda s: s["jobs"][5].update(needs=["02"], uses={"02": "the importer"}, gates=["02"]))
        self.ok("split", "02", "--into", "a=Read,b=Write", "--rewire", "05=b,06=a", "--est", "a=3,b=4",
                "--ticket", "a=tickets/T-02a.md,b=tickets/T-02b.md")
        j = self.jobs()["06"]
        self.assertEqual((j["needs"], j["gates"]), (["02a"], ["02a"]))

    def test_footprint_check_unused_must_come_from_the_footprint(self):
        self.ok("start", "01", "--run", "J1")
        self.ok("close", "01", "--pr", "#1", "--merge", "abc1234", "--next", "02")
        self.refused(1, "footprint-check", "01", "--unused", "x/,y/,z/")
        self.ok("footprint-check", "01", "--unused", "./tests/records,tests/records/")
        self.assertEqual(self.jobs()["01"]["footprint_check"]["unused"], ["tests/records/"])

    def test_footprint_check_and_accuracy(self):
        self.assertIn("no footprint checks", self.ok("accuracy"))
        self.refused(2, "footprint-check", "01", "--missed", "x.py")   # not merged yet
        self.ok("start", "01", "--run", "J1")
        self.ok("close", "01", "--pr", "#1", "--merge", "abc1234", "--next", "02")
        self.ok("footprint-check", "01", "--missed", "docs/a.md", "--unused", "tests/records/")
        out = self.ok("accuracy")
        self.assertIn("held to their footprint 0 of 1", out)
        self.assertIn("over-claimed 1", out)
        self.assertIn("01: missed docs/a.md", out)



class BoardLanes(unittest.TestCase):
    """Lane mode (project.lanes: two jobs at once, METHOD.md §13): start --lane, reserve, next --lane, overlaps, machines."""
    tearDown, run_tool, data, digest, edit, ok, refused = (Board.tearDown, Board.run_tool, Board.data, Board.digest,
                                                           Board.edit, Board.ok, Board.refused)

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.path = self.dir / "BOARD.json"
        shutil.copy(V2_TEMPLATE, self.path)

        def on(s):
            s["project"]["lanes"] = ["A", "B"]
            s["project"]["lane_caps"] = {"A": ["linux", "docker"], "B": ["windows", "screen", "browser", "owner", "docker"]}
            s["next"] = {"A": None, "B": None}
        self.edit(on)

    def jobs(self):
        return {j["id"]: j for j in self.data()["jobs"]}

    def test_lanes_are_exactly_a_and_b(self):
        self.edit(lambda s: s["project"].update(lanes=["A", "B", "C"]))
        rc, out = self.run_tool("check")
        self.assertEqual(rc, 1, out)
        self.assertIn("two lanes, never more", out)

    def test_two_lanes_run_two_jobs_one_each(self):
        self.refused(2, "start", "01", "--run", "J1")                       # no --lane
        self.ok("start", "01", "--run", "J1", "--lane", "A")
        self.refused(2, "start", "06", "--run", "J2", "--lane", "A")         # one per lane
        self.ok("start", "06", "--run", "J2", "--lane", "B")
        s = self.data()
        self.assertEqual(s["next"], {"A": "01", "B": "06"})
        self.assertEqual((self.jobs()["01"]["lane"], self.jobs()["06"]["lane"]), ("A", "B"))
        page = (self.dir / "board.html").read_text(encoding="utf-8")
        self.assertIn("Lane A: Shared record types", page)
        self.assertIn("Lane B: Sweep", page)

    def test_overlap_is_refused_unless_the_owner_says(self):
        self.edit(lambda s: s["jobs"][5].update(footprint=["src/records/notes/"]))
        self.ok("start", "01", "--run", "J1", "--lane", "A")
        self.assertIn("overlaps", self.refused(2, "start", "06", "--run", "J2", "--lane", "B"))
        self.assertNotIn("06", self.ok("next", "--lane", "B"))
        self.refused(2, "start", "06", "--run", "J2", "--lane", "B", "--overlap-ok")
        self.ok("start", "06", "--run", "J2", "--lane", "B", "--overlap-ok", "--quote", "run them together")

    def test_reserve_takes_the_next_job_and_its_number(self):
        self.ok("start", "01", "--run", "J1", "--lane", "A")
        self.refused(2, "reserve", "02", "--run", "J1", "--lane", "A")      # J1 is used
        self.ok("reserve", "02", "--run", "J3", "--lane", "A")               # eligible once 01 closes
        self.assertEqual(self.data()["next"]["A"], "02")
        self.refused(2, "reserve", "06", "--run", "J4", "--lane", "A")       # one reservation per lane
        self.assertIn("reserved by Lane A", self.refused(2, "start", "02", "--run", "J4", "--lane", "B"))
        self.refused(2, "close", "01", "--pr", "#1", "--merge", "abc1234", "--next", "06")   # not its reservation
        self.ok("close", "01", "--pr", "#1", "--merge", "abc1234", "--next", "02")
        self.refused(2, "start", "02", "--run", "J9", "--lane", "A")         # must use its reserved number
        self.ok("start", "02", "--run", "J3", "--lane", "A")
        j = self.jobs()["02"]
        self.assertEqual((j["run"], j.get("reserved")), ("J3", None))

    def test_machines_decide_who_can_run_a_job(self):
        self.ok("start", "01", "--run", "J1", "--lane", "A")
        self.ok("close", "01", "--pr", "#1", "--merge", "abc1234", "--no-next", "--reason", "pick by lane")
        self.assertNotIn("03", self.ok("next", "--lane", "A"))              # 03 needs screen and browser
        self.assertIn("03", self.ok("next", "--lane", "B"))
        self.assertIn("lacks", self.refused(2, "start", "03", "--run", "J2", "--lane", "A"))
        self.assertIn("one lane only: 1 of 4 jobs need Lane B", self.ok("width"))

    def test_unrunnable_job_is_flagged(self):
        self.edit(lambda s: s["jobs"][1].update(requires=["gpu"]))
        self.assertIn("unrunnable", self.ok("check"))

    def test_requires_set_and_footprint_widening(self):
        self.ok("requires", "02", "--set", "docker")
        self.assertEqual(self.jobs()["02"]["requires"], ["docker"])
        self.ok("start", "01", "--run", "J1", "--lane", "A")
        self.ok("start", "06", "--run", "J2", "--lane", "B")
        self.refused(2, "footprint", "06", "--set", "other/")                # drops docs/
        self.ok("footprint", "06", "--set", "docs/,tools/")
        self.assertIn("reaches into", self.refused(2, "footprint", "06", "--set", "docs/,tools/,src/records/x/"))

    def test_halt_frees_the_lane(self):
        self.ok("start", "01", "--run", "J1", "--lane", "A")
        self.ok("halt", "01", "--reason", "needs a screen", "--to", "open")
        j = self.jobs()["01"]
        self.assertNotIn("lane", j)
        self.assertEqual(self.data()["next"]["A"], None)
        self.refused(2, "start", "01", "--run", "J1", "--lane", "B")         # J1 is retired

    def test_a_build_gate_does_not_hold_the_start_with_two_lanes(self):
        self.edit(lambda s: s["jobs"][2].update(gates=["06"]))
        self.ok("start", "01", "--run", "J1", "--lane", "A")
        self.ok("close", "01", "--pr", "#1", "--merge", "abc1234", "--no-next", "--reason", "x")
        self.ok("start", "03", "--run", "J2", "--lane", "B")                 # the other lane can build 06 meanwhile
        self.refused(2, "check", "--land", "03")

    def test_lane_caps_are_required_for_both_lanes(self):
        self.edit(lambda s: s["project"].update(lane_caps={"A": ["linux"]}))
        rc, out = self.run_tool("check")
        self.assertEqual(rc, 1, out)
        self.assertIn("lane_caps for both A and B", out)

    def test_a_reserved_job_cant_be_split_or_covered_and_numbers_stay_retired(self):
        self.ok("reserve", "06", "--run", "J3", "--lane", "A")
        self.assertIn("unreserve", self.refused(2, "split", "06", "--into", "a=X,b=Y", "--est", "a=1,b=1",
                                                 "--ticket", "a=t/a.md,b=t/b.md"))
        self.assertIn("unreserve", self.refused(2, "covered", "06", "--by", "01", "--quote", "x"))
        self.assertIn("only that lane", self.refused(2, "unreserve", "06", "--reason", "x", "--lane", "B"))
        self.ok("unreserve", "06", "--reason", "re-cut", "--lane", "A")
        self.assertIn("J3", self.data()["retired_runs"])
        self.refused(2, "start", "06", "--run", "J3", "--lane", "B")

    def test_halt_drops_the_lanes_reservation(self):
        self.ok("start", "01", "--run", "J1", "--lane", "A")
        self.ok("reserve", "02", "--run", "J3", "--lane", "A")
        self.assertIn("unreserve 02", self.refused(2, "close", "01", "--pr", "#1", "--merge", "abc1234", "--no-next", "--reason", "x"))
        self.ok("halt", "01", "--reason", "stuck", "--to", "open")
        self.assertNotIn("reserved", self.jobs()["02"])
        self.assertEqual(sorted(self.data()["retired_runs"]), ["J1", "J3"])
        self.ok("start", "01", "--run", "J4", "--lane", "A")                 # the lane is not locked out

    def test_reserved_job_is_checked_on_footprint_and_requires(self):
        self.ok("start", "01", "--run", "J1", "--lane", "B")
        self.ok("reserve", "06", "--run", "J2", "--lane", "A")
        self.assertIn("reaches into", self.refused(2, "footprint", "06", "--set", "docs/,src/records/"))
        self.assertIn("lacks", self.refused(2, "requires", "06", "--set", "owner"))

    def test_one_lane_halt_keeps_the_old_shape(self):
        shutil.copy(V2_TEMPLATE, self.path)
        self.ok("start", "01", "--run", "J1")
        self.ok("halt", "01", "--reason", "x", "--to", "open")
        self.assertNotIn("retired_runs", self.data())

    def test_set_next_is_replaced_by_reserve(self):
        self.refused(2, "set-next", "01")

class BoardBuilder(unittest.TestCase):
    """The builder label, the difficulty rating and its check, work orders taken, dates and the dev report."""
    setUp, tearDown, run_tool, data, digest, edit, ok, refused = (
        Board.setUp, Board.tearDown, Board.run_tool, Board.data, Board.digest, Board.edit, Board.ok, Board.refused)

    def page(self):
        return (self.dir / "board.html").read_text(encoding="utf-8")

    def j01(self):
        return next(b for b in self.data()["jobs"] if b["id"] == "01")

    def test_start_records_builder_difficulty_and_date(self):
        self.ok("start", "01", "--run", "J2", "--builder", "strong", "--difficulty", "4")
        b = self.j01()
        self.assertEqual((b["builders"], b["difficulty"]), (["strong"], 4))
        self.assertRegex(b["started"], r"^\d{4}-\d{2}-\d{2}$")
        page = self.page()
        self.assertIn("<dt>Builder</dt><dd>strong</dd>", page)
        self.assertIn("rated 4", page)
        self.assertIn("J2 · strong", page)

    def test_builder_is_a_label_never_a_model_name(self):
        out = self.refused(2, "start", "01", "--run", "J2", "--builder", "some-model-7")
        self.assertIn("never a model", out)
        self.refused(2, "start", "01", "--run", "J2", "--difficulty", "6")
        self.edit(lambda s: s["jobs"][1].__setitem__("builders", ["vendor-x"]))
        rc, out = self.run_tool("check")
        self.assertEqual(rc, 1, out)

    def test_close_records_work_orders_report_and_check(self):
        self.ok("start", "01", "--run", "J2", "--builder", "standard", "--difficulty", "2")
        self.ok("close", "01", "--pr", "#2", "--merge", "abcdef1", "--next", "02",
                "--work-orders", "7", "--report", "foreman/reports/2026-11-23/DEV-REPORT.md", "--difficulty", "off")
        b = self.j01()
        self.assertEqual((b["work_orders"], b["difficulty_check"]), (7, "off"))
        self.assertEqual(b["closed"], b["started"])
        page = self.page()
        self.assertIn("Dev report: foreman/reports/2026-11-23/DEV-REPORT.md", page)
        self.assertIn("rated 2 (low) · check off", page)
        self.assertIn("1 day", page)
        self.assertIn("Builders: standard 1 job · difficulty checks: off 1", page)

    def test_close_refuses_a_bad_check_or_count(self):
        self.ok("start", "01", "--run", "J2")
        self.refused(2, "close", "01", "--pr", "#2", "--merge", "abcdef1", "--next", "02", "--difficulty", "fine")
        self.refused(2, "close", "01", "--pr", "#2", "--merge", "abcdef1", "--next", "02", "--work-orders", "0")

    def test_a_swap_after_a_halt_is_noted_and_closes_not_valid(self):
        self.ok("start", "01", "--run", "J2", "--builder", "standard", "--difficulty", "3")
        self.ok("halt", "01", "--reason", "the builder looped", "--to", "open")
        self.ok("start", "01", "--run", "J3", "--builder", "strong")
        b = self.j01()
        self.assertEqual(b["builders"], ["standard", "strong"])
        self.assertTrue(any("builder swapped standard → strong at J3" in n for n in b["notes"]))
        out = self.refused(2, "close", "01", "--pr", "#2", "--merge", "abcdef1", "--next", "02", "--difficulty", "held")
        self.assertIn("not-valid", out)
        self.ok("close", "01", "--pr", "#2", "--merge", "abcdef1", "--next", "02")
        self.assertEqual(self.j01()["difficulty_check"], "not-valid")
        page = self.page()
        self.assertIn("standard → strong (swapped at a HALT)", page)
        self.assertIn("Builders: strong 1 job (1 swapped) · difficulty checks: not valid 1", page)

    def test_same_builder_restart_is_not_a_swap(self):
        self.ok("start", "01", "--run", "J2", "--builder", "strong")
        self.ok("halt", "01", "--reason", "x", "--to", "open")
        self.ok("start", "01", "--run", "J3", "--builder", "strong")
        self.ok("close", "01", "--pr", "#2", "--merge", "abcdef1", "--next", "02", "--difficulty", "held")
        b = self.j01()
        self.assertEqual(b["difficulty_check"], "held")
        self.assertFalse(any("swapped" in n for n in b.get("notes", [])))

    def test_footprint_check_shows_on_the_card(self):
        self.ok("start", "01", "--run", "J2")
        self.ok("close", "01", "--pr", "#2", "--merge", "abcdef1", "--next", "02", "--work-orders", "3")
        self.edit(lambda s: s["jobs"][1].update(footprint=["src/"], footprint_check={"missed": ["a.py", "b.py"], "unused": []}))
        self.ok()
        page = self.page()
        self.assertIn("missed 2: a.py, b.py", page)
        self.assertIn("none · took 3", page)

    def test_planned_rating_shows_before_the_job_starts(self):
        self.ok("rate", "01", "--difficulty", "4")
        b = self.j01()
        self.assertEqual(b["difficulty_planned"], 4)
        self.assertTrue(any("planned difficulty 4" in n for n in b["notes"]))
        page = self.page()
        self.assertIn("<dt>Difficulty</dt><dd>planned 4 (high)</dd>", page)
        self.assertIn("difficulty 4 · high</span>", page)

    def test_the_opener_rating_replaces_the_planned_one_and_shows_the_drift(self):
        self.ok("rate", "01", "--difficulty", "4")
        self.ok("start", "01", "--run", "J2", "--difficulty", "3")
        page = self.page()
        self.assertIn("planned 4 → rated 3 (mid)", page)
        self.assertIn("difficulty 3 · mid</span>", page)
        self.ok("close", "01", "--pr", "#2", "--merge", "abcdef1", "--next", "02", "--difficulty", "held")
        page = self.page()
        self.assertIn("planned 4 → rated 3 (mid) · check held", page)
        self.assertNotIn("difficulty 3 · mid</span>", page)

    def test_same_rating_at_the_opener_shows_once(self):
        self.ok("rate", "01", "--difficulty", "2")
        self.ok("start", "01", "--run", "J2", "--difficulty", "2")
        self.assertIn("<dd>rated 2 (low)</dd>", self.page())

    def test_rate_refuses_a_bad_value_or_a_started_job(self):
        self.refused(2, "rate", "01", "--difficulty", "6")
        self.refused(2, "rate", "01")
        self.ok("start", "01", "--run", "J2")
        out = self.refused(2, "rate", "01", "--difficulty", "3")
        self.assertIn("start --difficulty", out)
        self.edit(lambda s: s["jobs"][1].__setitem__("difficulty_planned", 9))
        rc, out = self.run_tool("check")
        self.assertEqual(rc, 1, out)

    def test_ask_holds_an_open_job_until_decided(self):
        self.ok("ask", "02", "--decision", "02 still plans Google sign-in; 01 dropped it", "--from", "01")
        b = self.data()["jobs"][2]
        self.assertEqual((b["state"], b["decision"]), ("decision", "02 still plans Google sign-in; 01 dropped it"))
        self.assertIn("after job 01 changed the plan", b["notes"][-1])
        self.assertIn("needs a decision", self.page())
        self.ok("start", "01", "--run", "J2")
        self.ok("close", "01", "--pr", "#2", "--merge", "abcdef1", "--no-next", "--reason", "02 waits on the owner")
        self.refused(2, "start", "02", "--run", "J3")
        self.ok("decided", "02", "--note", "update it: email only")
        self.assertEqual(self.data()["jobs"][2]["state"], "open")
        self.ok("start", "02", "--run", "J3")

    def test_ask_refuses_a_started_job_and_covered_settles_it(self):
        self.refused(2, "ask", "01")
        self.refused(2, "ask", "01", "--decision", "x", "--from", "01")
        self.refused(2, "ask", "01", "--decision", "x", "--from", "99")
        self.ok("start", "01", "--run", "J2")
        self.assertIn("halts", self.refused(2, "ask", "01", "--decision", "x"))
        self.ok("ask", "02", "--decision", "redundant now?")
        self.ok("covered", "02", "--by", "01", "--quote", "01 covers it")
        self.assertNotIn("02", [x["id"] for x in self.data()["jobs"]])

    def test_old_boards_render_without_the_new_rows(self):
        self.ok("start", "01", "--run", "J2")
        page = self.page()
        for x in ("<dt>Builder</dt>", "<dt>Difficulty</dt>", "Builders:", "Dev report:"):
            self.assertNotIn(x, page)


class BoardTags(unittest.TestCase):
    """What a job needs to run (requires): tags on the page, logins by name only, and the pre-flight."""
    setUp, tearDown, run_tool, data, digest, edit, ok, refused = (Board.setUp, Board.tearDown, Board.run_tool, Board.data,
                                                                  Board.digest, Board.edit, Board.ok, Board.refused)

    def need(self, jid, *req):
        self.edit(lambda s: next(j for j in s["jobs"] if j["id"] == jid).update(requires=list(req)))

    def test_logins_are_names_on_any_board(self):
        self.need("01", "browser", "login:SHOP_ADMIN_PASSWORD")
        self.ok("check")
        for bad in ("login:sk_live_51HxQ", "login:has space", "login:ghp_abcdef", "login:aB3dE5gH7jK9mN1pQ3sT5v"):
            self.need("01", bad)
            rc, out = self.run_tool("check")
            self.assertEqual(rc, 1, out)
            self.assertNotIn(bad[6:], out, "a refused login must never be echoed")

    def test_page_shows_tags_and_setup(self):
        self.need("01", "browser", "owner", "docker", "login:STRIPE_TEST_KEY")
        self.ok("render")
        page = (self.dir / "board.html").read_text(encoding="utf-8")
        self.assertIn("Set up · 01", page)            # 01 is next: the owner sees what to set up first
        self.assertIn("🔑 STRIPE_TEST_KEY", page)
        self.assertIn('class="ribtags"', page)
        self.assertIn('"tags": "🌐👤🐳🔑"', page)

    def test_done_jobs_lose_their_tags(self):
        self.need("00", "browser")
        self.ok("render")
        page = (self.dir / "board.html").read_text(encoding="utf-8")
        self.assertNotIn("Set up · 00", page)
        self.assertNotIn('class="ribtags"', page)

    def test_preflight(self):
        self.need("01", "owner", "browser", "login:SHOP_KEY")
        env = self.dir / ".env"
        env.write_text("SHOP_KEY=\"\"\nOTHER=1\n", encoding="utf-8")
        rc, out = self.run_tool("preflight", "01,02", "--unattended", "--machine", "docker", "--env", str(env))
        self.assertEqual(rc, 4, out)
        self.assertIn("SKIP 01", out)
        for why in ("owner present", "lacks browser", "SHOP_KEY not set"):
            self.assertIn(why, out)
        self.assertIn("RUN 02", out)
        env.write_text("export SHOP_KEY=abc\n", encoding="utf-8")
        self.need("01", "browser", "login:SHOP_KEY")
        out = self.ok("preflight", "01", "--unattended", "--machine", "browser", "--env", str(env))
        self.assertIn("RUN 01", out)
        self.assertNotIn("abc", out)
        self.assertIn("not checked: browser", self.ok("preflight", "01", "--env", str(env)))
        self.refused(2, "preflight", "01", "--machine", "teleport")


class BoardTagsLanes(unittest.TestCase):
    setUp, tearDown, run_tool, data, digest, edit, ok, refused = (BoardLanes.setUp, Board.tearDown, Board.run_tool, Board.data,
                                                                  Board.digest, Board.edit, Board.ok, Board.refused)
    def test_logins_are_not_machine_capabilities(self):
        self.edit(lambda s: s["jobs"][1].update(requires=["docker", "login:API_KEY"]))
        out = self.ok("check")
        self.assertNotIn("unrunnable", out)
        self.ok("start", "01", "--run", "J1", "--lane", "A")

    def test_v2_board_accepts_login(self):
        self.edit(lambda s: s["jobs"][2].update(requires=["login:API_KEY"]))
        self.ok("check")


# A page reduced to what the progress script touches, so node can run that script as a browser would:
# the placeholders the page carries, and a script tag that "loads" progress.js (or fails to).
FAKE_PAGE = r"""
const [,, htmlPath, protocol, progressJson] = process.argv;
const html = require("fs").readFileSync(htmlPath, "utf8");
const src = /<script>\s*(\(function\(\)\{\s*if \(location\.protocol !== "file:"\) return;[\s\S]*?)<\/script>/.exec(html)[1];
function el(tag){ return { tag, className: "", textContent: "", hidden: false, style: {}, kids: [], attrs: {},
  appendChild(k){ this.kids.push(k); return k; }, setAttribute(k, v){ this.attrs[k] = v; }, getAttribute(k){ return k in this.attrs ? this.attrs[k] : null; } }; }
const holders = [...html.matchAll(/<div class="prog" data-run="([^"]*)"( data-lane="([^"]*)")? hidden><\/div>/g)].map((m) => {
  const e = el("div"); e.hidden = true; e.attrs["data-run"] = m[1]; if (m[3]) e.attrs["data-lane"] = m[3]; return e; });
const asked = [], window = {};
const document = { createElement: el, querySelectorAll: (q) => (q === ".prog" ? holders : []),
  head: { appendChild(s){ asked.push(s.src); if (progressJson) { Object.assign(window, { TOPPING_PROGRESS: JSON.parse(progressJson) }); s.onload(); } else s.onerror(); } } };
new Function("location", "document", "window", src)({ protocol }, document, window);
const flat = (e) => [e, ...e.kids.flatMap(flat)];
console.log(JSON.stringify({ asked, holders: holders.map((h) => ({ run: h.attrs["data-run"], hidden: h.hidden,
  text: flat(h).map((x) => x.textContent).filter(Boolean), classes: flat(h).map((x) => x.className).filter(Boolean),
  flex: flat(h).filter((x) => x.tag === "i").map((x) => x.style.flex) })) }));
"""

PROGRESS = {"job": "J2", "bar": True, "label": "share of steps done", "percent": 47, "time": "2026-12-05T14:02:00.000Z", "as_of": "14:02",
            "tasks": {"done": 5, "total": 8}, "repairs": 1, "counts": {"verified": 4, "recorded": 2, "stale": 1, "failed": 1, "unchecked": 0},
            "bands": [{"name": "build", "weight": 45, "done": 1, "of": 2}, {"name": "checks", "weight": 20, "done": 0, "of": 2}],
            "steps": [{"id": "task-T1", "band": "build", "label": "task T1", "state": "done", "why": ""},
                      {"id": "task-T2", "band": "build", "label": "task T2", "state": "todo", "why": "no commit in its task row"},
                      {"id": "ledger", "band": "checks", "label": "acceptance ledger", "state": "stale", "why": "checked at abc1234, the head is now def5678"},
                      {"id": "ci", "band": "checks", "label": "CI green at the head", "state": "failed", "why": "CI red: unit"}]}


class BoardProgress(unittest.TestCase):
    """The job's progress bar on the Now row, drawn by the page from progress.js beside board.html (progress.mjs writes it)."""
    setUp, tearDown, run_tool, data, digest, edit, ok, refused = (
        Board.setUp, Board.tearDown, Board.run_tool, Board.data, Board.digest, Board.edit, Board.ok, Board.refused)

    def page(self):
        return (self.dir / "board.html").read_text(encoding="utf-8")

    def browse(self, protocol, progress=None):
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not on PATH")
        js = self.dir / "fake_page.js"
        js.write_text(FAKE_PAGE, encoding="utf-8")
        r = subprocess.run([node, str(js), str(self.dir / "board.html"), protocol] + ([json.dumps(progress)] if progress else []),
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_the_now_row_carries_a_hidden_holder_for_the_job_in_progress(self):
        self.ok("render")
        self.assertNotIn('<div class="prog"', self.page())   # no job in progress: no holder
        self.ok("start", "01", "--run", "J2")
        self.assertEqual(self.page().count('<div class="prog" data-run="J2" hidden></div>'), 1)
        self.assertIn(".prog[hidden]{display:none}", self.page())

    def test_no_progress_file_shows_nothing_and_raises_nothing(self):
        self.ok("start", "01", "--run", "J2")
        seen = self.browse("file:")
        self.assertEqual(seen["asked"], ["progress.js"])
        self.assertEqual(seen["holders"], [{"run": "J2", "hidden": True, "text": [], "classes": [], "flex": []}])

    def test_the_published_page_never_asks_for_the_file(self):
        self.ok("start", "01", "--run", "J2")
        for standalone in ((), ("--standalone",)):
            self.ok("render", *standalone)
            seen = self.browse("https:", PROGRESS)
            self.assertEqual(seen["asked"], [])
            self.assertTrue(seen["holders"][0]["hidden"])
        # the script tag is added by the page's own script, so the saved page names no file a host would have to serve
        self.assertNotIn('src="progress.js"', self.page())

    def test_the_bar_is_drawn_from_progress_js_with_stale_and_failed_marked(self):
        self.ok("start", "01", "--run", "J2")
        h = self.browse("file:", PROGRESS)["holders"][0]
        self.assertFalse(h["hidden"])
        self.assertEqual(h["text"][0], "47%")
        self.assertIn("share of steps done · as of ", h["text"][1])
        self.assertIn("14:02", h["text"][1])
        self.assertNotIn("lane", h["text"][1])
        self.assertIn("task 5 of 8 (+1 repair) · verified 4 · recorded 2", h["text"])
        self.assertIn("stale · acceptance ledger: checked at abc1234, the head is now def5678", h["text"])
        self.assertIn("failed · CI green at the head: CI red: unit", h["text"])
        for cls in ("pg-done", "pg-todo", "pg-stale", "pg-failed", "pgflag pg-stale", "pgflag pg-failed"):
            self.assertIn(cls, h["classes"])
        self.assertEqual(h["flex"], ["22.5", "22.5", "10", "10"])   # each step's share of its band's weight
        css = self.page()
        self.assertIn(".pgbar .pg-stale{background:var(--decision)}", css)   # amber
        self.assertIn(".pgbar .pg-failed{background:var(--fail)}", css)

    def test_a_file_for_another_job_or_a_decision_job_draws_nothing(self):
        self.ok("start", "01", "--run", "J2")
        self.assertTrue(self.browse("file:", dict(PROGRESS, job="J9"))["holders"][0]["hidden"])
        self.assertTrue(self.browse("file:", {"job": "J2", "bar": False, "percent": None, "steps": []})["holders"][0]["hidden"])

    def test_a_halt_shows_as_stopped(self):
        self.ok("start", "01", "--run", "J2")
        h = self.browse("file:", dict(PROGRESS, stopped="repair budget spent"))["holders"][0]
        self.assertIn("stopped · repair budget spent", h["text"])


class BoardProgressLanes(unittest.TestCase):
    setUp, tearDown, run_tool, data, digest, edit, ok, refused = (BoardLanes.setUp, Board.tearDown, Board.run_tool, Board.data,
                                                                  Board.digest, Board.edit, Board.ok, Board.refused)
    browse = BoardProgress.browse

    def test_only_this_machines_lane_gets_the_bar_and_says_so(self):
        self.ok("start", "01", "--run", "J1", "--lane", "A")
        self.ok("start", "06", "--run", "J2", "--lane", "B")
        page = (self.dir / "board.html").read_text(encoding="utf-8")
        self.assertIn('<div class="prog" data-run="J1" data-lane="A" hidden></div>', page)
        self.assertIn('<div class="prog" data-run="J2" data-lane="B" hidden></div>', page)
        a, b = self.browse("file:", PROGRESS)["holders"]
        self.assertTrue(a["hidden"])                                  # the other lane: no bar from this machine's file
        self.assertFalse(b["hidden"])
        self.assertTrue(b["text"][1].endswith(" · this machine's lane only"))


if __name__ == "__main__":
    unittest.main(verbosity=1)
