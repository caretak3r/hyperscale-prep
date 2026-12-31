import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_metrics(self):
        reqs = [
            {"arrival": 0, "first_token": 200, "finish": 1200, "output_tokens": 21},
            {"arrival": 0, "first_token": 1500, "finish": 2500, "output_tokens": 21},
            {"arrival": 100, "first_token": 300, "finish": 2300, "output_tokens": 21},
        ]
        m = impl.request_metrics(reqs, 1000, 60)
        self.assertEqual(m["ttft_p50"], 200)
        self.assertEqual(m["ttft_p99"], 1500)
        self.assertAlmostEqual(m["goodput"], 1 / 3)
        self.assertAlmostEqual(m["tpot_p99"], 100)

    def test_single_token(self):
        m = impl.request_metrics([{"arrival": 0, "first_token": 100, "finish": 100, "output_tokens": 1}], 1000, 50)
        self.assertEqual(m["tpot_p99"], 0.0)
        self.assertEqual(m["goodput"], 1.0)


class Todo2(unittest.TestCase):
    def test_capacity(self):
        waiting = [{"id": "a", "tokens": 3000}, {"id": "b", "tokens": 3000}, {"id": "c", "tokens": 2500}]
        r = impl.kv_admit(waiting, [{"id": "r", "tokens": 2000}], 8000, 10)
        self.assertEqual(r["admitted"], ["a", "b"])
        self.assertEqual(r["waiting"], ["c"])
        self.assertEqual(r["kv_used"], 8000)

    def test_max_seqs(self):
        waiting = [{"id": "a", "tokens": 10}, {"id": "b", "tokens": 10}]
        r = impl.kv_admit(waiting, [{"id": "r", "tokens": 10}], 1000, 2)
        self.assertEqual(r["admitted"], ["a"])


class Todo3(unittest.TestCase):
    def test_linear(self):
        self.assertAlmostEqual(impl.decode_step_ms(0), 8.0)
        self.assertAlmostEqual(impl.decode_step_ms(10), 14.0)


if __name__ == "__main__":
    unittest.main()
