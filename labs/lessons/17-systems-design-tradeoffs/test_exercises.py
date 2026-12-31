import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_ranking(self):
        options = {"cells": {"slo": 9, "blast": 9, "cost": 5}, "shared": {"slo": 7, "blast": 3, "cost": 9}}
        weights = {"slo": 3, "blast": 3, "cost": 1}
        r = impl.score_options(options, weights)
        self.assertEqual(r[0][0], "cells")
        self.assertAlmostEqual(r[0][1], (9 * 3 + 9 * 3 + 5) / 7, places=3)
        self.assertAlmostEqual(r[1][1], (7 * 3 + 3 * 3 + 9) / 7, places=3)

    def test_missing_counts_zero(self):
        r = impl.score_options({"a": {"slo": 10}}, {"slo": 1, "cost": 1})
        self.assertAlmostEqual(r[0][1], 5.0)


class Todo2(unittest.TestCase):
    def test_budget(self):
        r = impl.error_budget(0.999, 28, 20)
        self.assertAlmostEqual(r["budget_minutes"], 40.32)
        self.assertAlmostEqual(r["consumed"], 20 / 40.32)

    def test_cells_help(self):
        one = impl.error_budget(0.999, 28, 40, cells=1)
        many = impl.error_budget(0.999, 28, 40, cells=10)
        self.assertGreater(many["fleet_availability"], one["fleet_availability"])
        shared = impl.error_budget(0.999, 28, 40, cells=10, shared_failure_fraction=1.0)
        self.assertAlmostEqual(shared["fleet_availability"], one["fleet_availability"])


LIMITS = {"max_success_drop": 0.001, "max_p99_ratio": 1.2, "max_burn": 2.0}


class Todo3(unittest.TestCase):
    def test_pass(self):
        r = impl.canary_gate({"success_rate": 0.9995, "p99_ms": 210}, {"success_rate": 0.9995, "p99_ms": 200}, LIMITS)
        self.assertTrue(r["promote"])

    def test_latency_hidden(self):
        r = impl.canary_gate({"success_rate": 0.9995, "p99_ms": 400}, {"success_rate": 0.9995, "p99_ms": 200}, LIMITS)
        self.assertFalse(r["promote"])
        self.assertIn("latency regression", r["reasons"])

    def test_success(self):
        r = impl.canary_gate({"success_rate": 0.995, "p99_ms": 200}, {"success_rate": 0.9995, "p99_ms": 200}, LIMITS)
        self.assertFalse(r["promote"])
        self.assertIn("success drop", r["reasons"])


if __name__ == "__main__":
    unittest.main()
