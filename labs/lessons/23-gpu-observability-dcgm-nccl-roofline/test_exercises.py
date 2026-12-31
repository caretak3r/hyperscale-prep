import unittest

import labkit

impl = labkit.load_impl()


def s(**kw):
    d = {"temperature_c": 60, "xid_count_1h": 0, "uncorrectable_remapped_rows": 0, "remap_failure": False, "throttled": False, "ecc_uncorrected": 0}
    d.update(kw)
    return d


class Todo1(unittest.TestCase):
    def test_healthy(self):
        self.assertEqual(impl.gpu_health(s())["state"], "healthy")

    def test_warning(self):
        h = impl.gpu_health(s(temperature_c=88))
        self.assertEqual(h["state"], "warning")
        self.assertIn("high temperature", h["reasons"])
        self.assertEqual(impl.gpu_health(s(xid_count_1h=1))["state"], "warning")

    def test_critical(self):
        self.assertEqual(impl.gpu_health(s(xid_count_1h=3))["state"], "critical")
        self.assertEqual(impl.gpu_health(s(remap_failure=True))["state"], "critical")
        self.assertEqual(impl.gpu_health(s(uncorrectable_remapped_rows=2))["state"], "critical")


class Todo2(unittest.TestCase):
    def test_actions(self):
        self.assertEqual(impl.remediation({"state": "healthy", "reasons": []}), "none")
        self.assertEqual(impl.remediation({"state": "warning", "reasons": ["XID"]}), "monitor")
        self.assertEqual(impl.remediation({"state": "critical", "reasons": []}), "drain_and_rma")
        self.assertEqual(impl.remediation({"state": "warning", "reasons": ["XID"]}, xid_after_reboot=1), "drain_and_rma")


class Todo3(unittest.TestCase):
    def test_bounds(self):
        peak_flops, peak_bw = 35.6e12, 936e9  # RTX 3090 FP32 and memory bandwidth, approximate
        decode = impl.roofline(1e12, 500e9, peak_flops, peak_bw)
        self.assertEqual(decode["bound"], "memory")
        big = impl.roofline(30e12, 100e9, peak_flops, peak_bw)
        self.assertEqual(big["bound"], "compute")
        self.assertAlmostEqual(decode["ridge"], peak_flops / peak_bw)


if __name__ == "__main__":
    unittest.main()
