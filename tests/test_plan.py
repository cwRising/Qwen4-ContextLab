import unittest

from contextlab.plan import cells, jobs, read, summary


class Matrix(unittest.TestCase):
    def setUp(self):
        self.p = read("plans/rtx-pro-6000.json")

    def identifiers(self, pilot):
        return {
            j["id"] for c, *_ in cells(self.p, pilot) for j in jobs(self.p, c, pilot)
        }

    def test_budget(self):
        self.assertEqual(summary(self.p)["total_gpu_hours"], 750)
        self.assertEqual(summary(self.p, True)["total_gpu_hours"], 10)
        self.p["samples"] += 1
        with self.assertRaises(ValueError):
            summary(self.p)

    def test_long_window_pilot(self):
        import csv

        pilot = summary(self.p, True)
        self.assertEqual(pilot["ceiling_hours"], 10)
        self.assertEqual(pilot["planned_measurement_hours"], 6)
        self.assertEqual(pilot["cells"], 30)
        self.assertEqual([w["tokens"] for w in pilot["windows"][:2]], [131072, 262144])
        self.assertEqual([w["requests"] for w in pilot["windows"]], [24] * 5)
        with open("guides/pilot-timings.csv", newline="") as f:
            rows = list(csv.DictReader(f))
        expected = [(q, str(n), mode, "4") for _, q, n, mode in cells(self.p, True)]
        self.assertCountEqual(
            [(r["weights"], r["window_tokens"], r["profile"], r["planned_attempts"])
             for r in rows], expected
        )
        self.p["pilot"]["setup_hours"] += 1
        with self.assertRaises(ValueError):
            summary(self.p, True)

    def test_subset(self):
        full, pilot = self.identifiers(False), self.identifiers(True)
        self.assertEqual(len(full), 14400)
        self.assertEqual(len(pilot), 120)
        self.assertLess(pilot, full)

    def test_matched(self):
        for c, *_ in cells(self.p):
            self.assertEqual([r["seed"] for r in jobs(self.p, c)], list(range(480)))

    def test_window_hours(self):
        full = summary(self.p)
        self.assertEqual([w["hours"] for w in full["windows"]], [24, 48, 96, 192, 360])
        self.assertEqual(full["planned_measurement_hours"], 720)
        self.assertEqual(full["gpu_count"], 1)
        self.assertEqual(full["memory_gb"], 96)
        self.assertEqual(full["ceiling_hours"], full["total_gpu_hours"])
        self.p["pilot"]["samples"] = 161
        with self.assertRaises(ValueError):
            summary(self.p, True)
