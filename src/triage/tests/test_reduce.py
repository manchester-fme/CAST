#!/usr/bin/env python3
"""Tests for reduce.py's --reducer ddsmt path.

Uses the fake target solver from test_dedup.py (scripted via (set-info ...)
directives, see fake_solver_lib.py). 
"""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import dedup  # noqa: E402
import reduce  # noqa: E402

TESTS_DIR = Path(__file__).resolve().parent
TARGET_CMD = str(TESTS_DIR / "fake_target_solver.py")

# A crash trigger padded with assertions the crash does not depend on:
# the fake target "segfaults" on any file that keeps the directive.
TRIGGER = """\
(set-logic ALL)
(set-info :fake-target-verdict "segfault")
(declare-fun x () Int)
(declare-fun y () Int)
(declare-fun z () Int)
(assert (> (+ x y) (* 2 z)))
(assert (or (= x 1) (= y 2) (< z 7)))
(assert (distinct x y z))
(check-sat)
"""


class ReduceDdsmtTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.trigger = self.tmp / "crash-demo.smt2"
        self.trigger.write_text(TRIGGER)
        self.out_dir = self.tmp / "reduced_out"

    def tearDown(self):
        shutil.rmtree(self.tmp)

    @unittest.skipUnless(shutil.which("ddsmt"), "ddsmt not installed")
    def test_ddsmt_shrinks_and_keeps_the_bug(self):
        before_msg = dedup.confirm_crash(self.trigger, TARGET_CMD)
        work_file = reduce.reduce(self.trigger, TARGET_CMD, None, self.out_dir,
                                  "creduce", None, reducer="ddsmt")

        # smaller, and the same crash still confirms on the result
        self.assertLess(work_file.stat().st_size, self.trigger.stat().st_size)
        self.assertEqual(dedup.confirm_crash(work_file, TARGET_CMD), before_msg)

        # one stats entry, consistent with the file on disk
        stats = json.loads((self.out_dir / "reduce_stats.json").read_text())
        self.assertEqual(len(stats), 1)
        self.assertEqual(stats[0]["reducer"], "ddsmt")
        self.assertEqual(stats[0]["bytes_before"], len(TRIGGER))
        self.assertEqual(stats[0]["bytes_after"], work_file.stat().st_size)
        self.assertGreater(stats[0]["solver_calls"], 0)

    def test_missing_ddsmt_binary_is_a_usage_error(self):
        with self.assertRaises(SystemExit) as cm:
            reduce.reduce(self.trigger, TARGET_CMD, None, self.out_dir,
                          "creduce", None, reducer="ddsmt", ddsmt_bin="no-such-ddsmt")
        self.assertEqual(cm.exception.code, reduce.ERR_USAGE)


if __name__ == "__main__":
    unittest.main()
