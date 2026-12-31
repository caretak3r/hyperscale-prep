import unittest

import labkit

impl = labkit.load_impl()


def cl(**kw):
    c = {"control_plane_ok": True, "cni_ok": True, "dns_ok": True, "csi_ok": True, "probe_ok": True,
         "nodes_ready": 10, "nodes_desired": 10}
    c.update(kw)
    return c


class Todo1(unittest.TestCase):
    def test_ready(self):
        self.assertTrue(impl.cluster_ready(cl()))

    def test_probe(self):
        self.assertFalse(impl.cluster_ready(cl(probe_ok=False)))

    def test_dns_csi(self):
        self.assertFalse(impl.cluster_ready(cl(dns_ok=False)))
        self.assertFalse(impl.cluster_ready(cl(csi_ok=False)))

    def test_nodes(self):
        self.assertFalse(impl.cluster_ready(cl(nodes_ready=7)))


RECORDS = [
    {"template": "gpu-v2", "requested_at": 0, "ready_at": 20},
    {"template": "gpu-v2", "requested_at": 0, "ready_at": 25},
    {"template": "gpu-v2", "requested_at": 5, "ready_at": 30},
    {"template": "cpu-v1", "requested_at": 0, "ready_at": 15},
    {"template": "cpu-v1", "requested_at": 0, "ready_at": None},
]


class Todo2(unittest.TestCase):
    def test_success(self):
        s = impl.provisioning_stats(RECORDS)
        self.assertAlmostEqual(s["success_rate"], 0.8)
        self.assertAlmostEqual(s["by_template"]["cpu-v1"], 0.5)
        self.assertAlmostEqual(s["by_template"]["gpu-v2"], 1.0)

    def test_p95(self):
        s = impl.provisioning_stats(RECORDS)
        self.assertEqual(s["p95_lead_minutes"], 25)

    def test_none_ready(self):
        s = impl.provisioning_stats([{"template": "x", "requested_at": 0, "ready_at": None}])
        self.assertIsNone(s["p95_lead_minutes"])
        self.assertEqual(s["success_rate"], 0.0)


NODES = ["n%02d" % i for i in range(1, 11)]


class Todo3(unittest.TestCase):
    def test_all_ok(self):
        r = impl.upgrade_pool(NODES, 3)
        self.assertEqual(r["upgraded"], NODES)
        self.assertFalse(r["halted"])

    def test_halt(self):
        r = impl.upgrade_pool(NODES, 3, fail_nodes=["n05"])
        self.assertTrue(r["halted"])
        self.assertEqual(r["failed"], ["n05"])
        self.assertEqual(r["upgraded"], ["n01", "n02", "n03", "n04", "n06"])


if __name__ == "__main__":
    unittest.main()
