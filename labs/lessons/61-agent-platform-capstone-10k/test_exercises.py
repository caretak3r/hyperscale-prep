import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_capacity(self):
        c = impl.capacity(10000)
        self.assertAlmostEqual(c["tasks_per_s"], 10000 / 360)
        self.assertAlmostEqual(c["peak_tasks_per_s"], 20000 / 360)
        self.assertAlmostEqual(c["calls_per_s"], 10000 / 12)
        self.assertAlmostEqual(c["output_tok_s"], 10000 / 12 * 500)
        self.assertAlmostEqual(c["uncached_input_tok_s"], 10000 / 12 * 8000 * 0.3)
        self.assertAlmostEqual(c["sandboxes"], 6000)
        self.assertAlmostEqual(c["warm_pool"], 6000 / 360 * 2 * 30)
        self.assertAlmostEqual(c["browsers"], 1500)
        self.assertAlmostEqual(c["per_cell_calls_per_s"], 10000 / 12 / 4)


class Todo2(unittest.TestCase):
    def test_cost(self):
        c = impl.task_cost()
        self.assertAlmostEqual(c["cached"], 0.0168)
        self.assertAlmostEqual(c["uncached"], 0.072)
        self.assertAlmostEqual(c["output"], 0.06)
        self.assertAlmostEqual(c["total"], 0.0168 + 0.072 + 0.06 + 0.0012 + 0.0006)
        self.assertGreater(c["token_share"], 0.98)


class Todo3(unittest.TestCase):
    def test_layered(self):
        r = impl.layered_availability(20)
        self.assertAlmostEqual(r["task_availability"], 0.999 ** 20)
        r = impl.layered_availability(20, retries=1)
        self.assertGreater(r["task_availability"], 0.9999)


class Todo4(unittest.TestCase):
    def test_kill(self):
        runs = [{"id": "r1", "token_age_s": 0, "step_s": 12}, {"id": "r2", "token_age_s": 595, "step_s": 12}]
        r = impl.kill_switch_stop(runs, block_new=True, cancel_runs=False, token_ttl_s=600)
        self.assertEqual(r["per_run"], {"r1": 600, "r2": 5})
        self.assertEqual(r["actions_after_switch"], 1)
        r = impl.kill_switch_stop(runs, cancel_runs=True)
        self.assertEqual(r["last_stop_s"], 0)
        self.assertEqual(r["actions_after_switch"], 0)


if __name__ == "__main__":
    unittest.main()
