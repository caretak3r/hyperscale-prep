import unittest

import labkit

impl = labkit.load_impl()

REL = {"digest": "sha256:abc", "bundle_digest": "b1", "ttft_slo_ms": 1000}


class Todo1(unittest.TestCase):
    def test_ready(self):
        s = {"warm_digest": "sha256:abc", "bundle_digest": "b1", "synthetic_ttft_p99_ms": 600, "pods_ready": 8}
        self.assertTrue(impl.survivor_ready(s, REL)["ready"])
        cold = dict(s, warm_digest=None, synthetic_ttft_p99_ms=9000)
        r = impl.survivor_ready(cold, REL)
        self.assertFalse(r["ready"])
        self.assertEqual(r["reasons"], ["digest not warm", "synthetic TTFT above SLO"])
        self.assertIn("bundle mismatch", impl.survivor_ready(dict(s, bundle_digest="b0"), REL)["reasons"])


class Todo2(unittest.TestCase):
    def test_shift(self):
        p = impl.shift_plan(100, 40, 50)
        self.assertEqual((p["spare"], p["shifted"], p["shed"], p["full"]), (60, 50, 0, True))
        p = impl.shift_plan(100, 70, 50)
        self.assertEqual((p["shifted"], p["shed"], p["full"]), (30, 20, False))


class Todo3(unittest.TestCase):
    def test_rto(self):
        tl = [{"t_min": 0, "shifted": False, "slo_met": False}, {"t_min": 1.5, "shifted": True, "slo_met": False},
              {"t_min": 10, "shifted": True, "slo_met": False}, {"t_min": 25, "shifted": True, "slo_met": True},
              {"t_min": 30, "shifted": True, "slo_met": True}, {"t_min": 35, "shifted": True, "slo_met": True}]
        r = impl.failover_rto(tl)
        self.assertEqual(r["shift_complete_min"], 1.5)
        self.assertEqual(r["rto_min"], 25)
        self.assertTrue(r["failback_allowed"])
        tl[-1]["slo_met"] = False
        self.assertFalse(impl.failover_rto(tl)["failback_allowed"])


if __name__ == "__main__":
    unittest.main()
