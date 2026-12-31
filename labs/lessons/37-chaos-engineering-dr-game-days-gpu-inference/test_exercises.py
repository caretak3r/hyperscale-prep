import unittest

import labkit

impl = labkit.load_impl()

H = {"min_availability": 0.999, "max_ttft_p99_ms": 1000}


class Todo1(unittest.TestCase):
    def test_steady(self):
        self.assertTrue(impl.steady_state({"availability": 0.9995, "ttft_p99_ms": 700}, H)["ok"])
        r = impl.steady_state({"availability": 0.99, "ttft_p99_ms": 1500}, H)
        self.assertEqual(r["violations"], ["availability", "ttft"])


class Todo2(unittest.TestCase):
    def test_abort(self):
        s = [{"t_min": t, "availability": 0.9999, "ttft_p99_ms": 600} for t in range(5)]
        s[3]["availability"] = 0.95
        r = impl.run_drill(s, H, 30, 1)
        self.assertEqual(r["outcome"], "aborted")
        self.assertEqual(r["abort_triggered_min"], 3)
        self.assertEqual(r["fault_removed_min"], 4)

    def test_complete(self):
        s = [{"t_min": t, "availability": 0.9999, "ttft_p99_ms": 600} for t in range(40)]
        r = impl.run_drill(s, H, 30)
        self.assertEqual(r["outcome"], "completed")
        self.assertEqual(r["fault_removed_min"], 30)


class Todo3(unittest.TestCase):
    def test_budget(self):
        s = [{"availability": 0.999}] * 10 + [{"availability": 0.9}] * 2
        b = impl.budget_spent(s, 0.999, 43200, 0.1)
        self.assertAlmostEqual(b["error_minutes"], 10 * 0.001 + 2 * 0.1)
        self.assertAlmostEqual(b["budget_minutes"], 43.2)


if __name__ == "__main__":
    unittest.main()
