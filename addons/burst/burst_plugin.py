"""Burst's pytest plugin. It is sent with the code and loaded on each cloud machine; nothing loads it on yours.

It writes one JSON file, $BURST_RAN: how many tests this machine collected before the split and a fingerprint of that
list, how many the split gave it, how many passed, failed and so on, and the time of each test it ran. burst_pytest.py compares the machines' files, so a
test that no machine ran can never pass unnoticed.
"""
import hashlib
import json
import os

import pytest

_seen = {}
_times = {}


@pytest.hookimpl(trylast=True)
def pytest_collection_modifyitems(items):
    # pytest-split registers after this plugin, so its own trylast hook runs after this one: here the list is still whole
    ids = [i.nodeid for i in items]
    _seen["total"] = len(set(ids))
    _seen["list"] = hashlib.sha256("\n".join(ids).encode("utf-8", "replace")).hexdigest()


def pytest_collection_finish(session):
    _seen["selected"] = len({i.nodeid for i in session.items})
    if hasattr(session.config, "workeroutput"):
        session.config.workeroutput["burst_seen"] = dict(_seen)


@pytest.hookimpl(optionalhook=True)
def pytest_testnodedown(node, error):
    _seen.update(getattr(node, "workeroutput", {}).get("burst_seen", {}))


def pytest_runtest_logreport(report):
    _times[report.nodeid] = _times.get(report.nodeid, 0.0) + report.duration


def counts(config):
    """What pytest's closing line counts, read from its own tallies: -q drops that line's borders and -qq the line."""
    rep = config.pluginmanager.get_plugin("terminalreporter")
    if rep is None:
        return None
    return {k: sum(1 for r in rep.stats.get(k, ()) if getattr(r, "count_towards_summary", True))
            for k in ("failed", "passed", "skipped", "xfailed", "xpassed", "error")}


@pytest.hookimpl(trylast=True)
def pytest_sessionfinish(session):
    out = os.environ.get("BURST_RAN")
    if out and not hasattr(session.config, "workerinput"):
        with open(out, "w", encoding="utf-8") as f:
            json.dump({**_seen, "counts": counts(session.config), "times": {k: round(v, 4) for k, v in _times.items()}}, f)
