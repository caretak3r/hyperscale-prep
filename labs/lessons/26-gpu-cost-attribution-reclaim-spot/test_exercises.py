import unittest

import labkit

impl = labkit.load_impl()

PRICES = {"reserved": 2.0, "on_demand": 3.0, "spot": 1.0}


class Todo1(unittest.TestCase):
    def test_costs(self):
        recs = [
            {"tenant": "a", "gpu_hours": 10, "purchase": "reserved"},
            {"tenant": "b", "gpu_hours": 5, "purchase": "spot"},
            {"tenant": "a", "gpu_hours": 4, "purchase": "reserved", "mig": True, "parent_metered": True},
            {"tenant": None, "reserved_idle_hours": 3},
        ]
        c = impl.attribute_cost(recs, PRICES)
        self.assertAlmostEqual(c["a"], 20.0)
        self.assertAlmostEqual(c["b"], 5.0)
        self.assertAlmostEqual(c["reserved_idle"], 6.0)


class Todo2(unittest.TestCase):
    def test_waste(self):
        ints = [{"gpus": 8, "minutes_since_checkpoint": 30, "checkpointed_before_deadline": True},
                {"gpus": 8, "minutes_since_checkpoint": 15, "checkpointed_before_deadline": False}]
        w = impl.restart_waste(ints, 1000)
        self.assertAlmostEqual(w["lost_gpu_hours"], 4 + 2 + 8 * 5 / 60)
        self.assertAlmostEqual(w["notice_handled"], 0.5)

    def test_none(self):
        self.assertEqual(impl.restart_waste([], 100)["waste_ratio"], 0.0)


class Todo3(unittest.TestCase):
    def test_savings(self):
        s = impl.spot_savings(3.0, 1.0, 100, 0.05)
        self.assertTrue(s["use_spot"])
        self.assertAlmostEqual(s["spot_cost"], 105.0)
        s = impl.spot_savings(3.0, 2.5, 100, 0.5)
        self.assertFalse(s["use_spot"])


if __name__ == "__main__":
    unittest.main()
