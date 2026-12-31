import unittest

import labkit

impl = labkit.load_impl()


def cell(name, kv=100, q=100, healthy=4, total=4, ttft=300, fabric=True):
    return {"name": name, "kv_seats_free": kv, "queue_headroom": q, "healthy_replicas": healthy, "total_replicas": total,
            "ttft_p99_ms": ttft, "fabric_ok": fabric}


class Todo1(unittest.TestCase):
    def test_min_resource(self):
        self.assertAlmostEqual(impl.cell_admit(cell("a", kv=80, q=50)), 50)
        self.assertAlmostEqual(impl.cell_admit(cell("a", kv=80, q=50, healthy=2)), 25)

    def test_unhealthy(self):
        self.assertEqual(impl.cell_admit(cell("a", ttft=2500)), 0)
        self.assertEqual(impl.cell_admit(cell("a", fabric=False)), 0)
        self.assertEqual(impl.cell_admit(cell("a", healthy=0)), 0)


class Todo2(unittest.TestCase):
    def test_weights(self):
        cells = [cell("a", kv=60), cell("b", kv=30), cell("c", kv=10)]
        w = impl.route_weights(cells)
        self.assertAlmostEqual(w["a"], 0.6)
        self.assertAlmostEqual(w["c"], 0.1)
        w = impl.route_weights(cells, draining=("a",))
        self.assertEqual(w["a"], 0)
        self.assertAlmostEqual(w["b"], 0.75)

    def test_brownout_gets_nothing(self):
        w = impl.route_weights([cell("a"), cell("b", ttft=3000)])
        self.assertEqual(w["b"], 0)
        self.assertAlmostEqual(w["a"], 1.0)


class Todo3(unittest.TestCase):
    def test_plan(self):
        cells = [cell("a", kv=60), cell("b", kv=60), cell("c", kv=60)]
        p = impl.failover_plan(cells, "c", 100)
        self.assertTrue(p["fits"])
        self.assertEqual(p["weights"]["c"], 0)
        self.assertEqual(p["retry_budget"], 10)
        p = impl.failover_plan(cells, "c", 150)
        self.assertFalse(p["fits"])


if __name__ == "__main__":
    unittest.main()
