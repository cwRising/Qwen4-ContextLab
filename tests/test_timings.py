import csv
import hashlib
import io
import json
import unittest

from contextlab.plan import cells, jobs, read
from contextlab.timings import export_timings


class Timings(unittest.TestCase):
    def setUp(self):
        self.plan = read("plans/rtx-pro-6000.json")
        digest = hashlib.sha256(json.dumps(self.plan, sort_keys=True).encode()).hexdigest()
        cell = next(cells(self.plan, True))[0]
        self.rows = [dict(job, tag="mock", plan=digest, status=status, elapsed_s=t)
                     for job, status, t in zip(jobs(self.plan, cell, True),
                                               ["ok", "error", "malformed"], [1, 20, 3])]

    def test_partial_and_failed(self):
        out = io.StringIO()
        export_timings(self.plan, self.rows[::-1], out)
        result = list(csv.DictReader(io.StringIO(out.getvalue())))
        self.assertEqual(len(result), 30)
        self.assertEqual(result[0]["trial_2_s"], "20")
        self.assertEqual(result[0]["trial_4_s"], "")
        self.assertEqual(float(result[0]["mean_valid_s"]), 2)
        self.assertEqual(result[0]["failed"], "1")
        self.assertEqual(result[1]["mean_valid_s"], "")

    def test_bad_data(self):
        for key, value in [("elapsed_s", -1), ("plan", "other"), ("tag", "other"),
                           ("id", "unknown"), ("elapsed_s", float("nan"))]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                export_timings(self.plan, [self.rows[0], dict(self.rows[1], **{key: value})],
                               io.StringIO())
