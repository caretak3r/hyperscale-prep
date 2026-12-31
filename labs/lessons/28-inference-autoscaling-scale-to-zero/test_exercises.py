import math
import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_desired(self):
        self.assertEqual(impl.desired_replicas(25000, 10000), 3)
        self.assertEqual(impl.desired_replicas(0, 10000), 1)
        self.assertEqual(impl.desired_replicas(0, 10000, min_replicas=0), 0)
        self.assertEqual(impl.desired_replicas(10 ** 6, 10000, max_replicas=20), 20)


class Todo2(unittest.TestCase):
    def test_pending_awareness_reduces_events(self):
        demand = [10] * 5 + [40] * 20
        aware = impl.simulate_autoscaler(demand, 10, 4, True)
        unaware = impl.simulate_autoscaler(demand, 10, 4, False)
        self.assertLessEqual(aware["scale_events"], unaware["scale_events"])
        self.assertLessEqual(max(aware["replicas_series"]), max(unaware["replicas_series"]))

    def test_lengths(self):
        r = impl.simulate_autoscaler([10] * 10, 10, 2, True)
        self.assertEqual(len(r["ready"]), 10)


class Todo3(unittest.TestCase):
    def test_zero(self):
        traffic = [5] * 3 + [0] * 10 + [5] * 5
        z = impl.scale_to_zero(traffic, 3, 4, 0)
        w = impl.scale_to_zero(traffic, 3, 4, 1)
        self.assertGreater(z["cold_delayed"], 0)
        self.assertEqual(w["cold_delayed"], 0)
        self.assertLess(z["gpu_steps"], w["gpu_steps"])


if __name__ == "__main__":
    unittest.main()
