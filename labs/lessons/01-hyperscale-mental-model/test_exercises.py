import unittest

import labkit

impl = labkit.load_impl()


def cell(name, region="us-east", **kw):
    c = {"name": name, "region": region, "zone": "a", "nodes": 200, "nodes_ready": 200,
         "apiserver_ok": True, "probe_ok": True, "dns_ok": True, "cni_ok": True,
         "api_availability": 0.9999}
    c.update(kw)
    return c


class Todo1(unittest.TestCase):
    def test_all_healthy(self):
        self.assertTrue(impl.cell_ready(cell("cell-01")))

    def test_probe_fails_but_apiserver_ok(self):
        self.assertFalse(impl.cell_ready(cell("cell-02", probe_ok=False)))

    def test_dns_or_cni_fails(self):
        self.assertFalse(impl.cell_ready(cell("cell-03", dns_ok=False)))
        self.assertFalse(impl.cell_ready(cell("cell-04", cni_ok=False)))


class Todo2(unittest.TestCase):
    def test_one_cell_burning(self):
        cells = [cell("cell-%02d" % i) for i in range(1, 13)]
        cells[4]["api_availability"] = 0.99
        h = impl.fleet_health(cells)
        self.assertAlmostEqual(h["share_in_slo"], 11 / 12)
        self.assertEqual(h["burning"], ["cell-05"])
        self.assertFalse(h["correlated"])

    def test_correlated_across_regions(self):
        cells = [cell("cell-%02d" % i, region=["us-east", "us-west", "eu-west"][i % 3]) for i in range(12)]
        cells[0]["api_availability"] = 0.98
        cells[1]["api_availability"] = 0.97
        h = impl.fleet_health(cells)
        self.assertTrue(h["correlated"])
        self.assertEqual(len(h["burning"]), 2)

    def test_two_burning_in_one_region_is_not_cross_region(self):
        cells = [cell("cell-%02d" % i) for i in range(1, 13)]
        cells[0]["api_availability"] = 0.98
        cells[1]["api_availability"] = 0.97
        self.assertFalse(impl.fleet_health(cells)["correlated"])

    def test_all_good(self):
        h = impl.fleet_health([cell("cell-01")])
        self.assertEqual(h["share_in_slo"], 1.0)
        self.assertEqual(h["burning"], [])


FLEET = [cell("cell-%02d" % i) for i in range(1, 13)]


class Todo3(unittest.TestCase):
    def test_waves_grow(self):
        p = impl.plan_waves(FLEET)
        self.assertFalse(p["halted"])
        self.assertEqual(len(p["waves"][0]), 1)
        self.assertEqual(sorted(p["upgraded"]), sorted(c["name"] for c in FLEET))
        self.assertGreaterEqual(len(p["waves"]), 3)
        self.assertEqual(len(set(p["upgraded"])), 12)

    def test_halt_on_bad_canary(self):
        p = impl.plan_waves(FLEET, unhealthy_after=["cell-01"])
        self.assertTrue(p["halted"])
        self.assertEqual(p["upgraded"], ["cell-01"])

    def test_halt_midway(self):
        p = impl.plan_waves(FLEET, unhealthy_after=["cell-02"])
        self.assertTrue(p["halted"])
        self.assertLess(len(p["upgraded"]), 12)


if __name__ == "__main__":
    unittest.main()
