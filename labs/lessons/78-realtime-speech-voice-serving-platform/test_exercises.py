import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_turn(self):
        r = impl.turn_latency({"endpoint": 500, "asr": 150, "llm_ttft": 250, "tts_first_audio": 120, "network": 60})
        self.assertEqual(r["total_ms"], 1080)
        self.assertTrue(r["within_budget"])
        self.assertEqual(r["largest_stage"], "endpoint")
        r = impl.turn_latency({"endpoint": 700, "asr": 200, "llm_ttft": 400, "tts_first_audio": 150})
        self.assertFalse(r["within_budget"])
        self.assertEqual(r["over_ms"], 250)


class Todo2(unittest.TestCase):
    def test_barge(self):
        r = impl.barge_in([{"time_ms": 0, "buffered_ms": 100}, {"time_ms": 5, "buffered_ms": 600}])
        self.assertEqual(r["stop_latencies"], [300, 800])
        self.assertEqual(r["max_ms"], 800)
        self.assertEqual(r["p95_ms"], 800)


class Todo3(unittest.TestCase):
    def test_slots(self):
        ev = [("start", 1), ("start", 2), ("leak", 1), ("start", 3), ("end", 2)]
        r = impl.slot_capacity(ev, 2)
        self.assertEqual(r["admitted"], 2)
        self.assertEqual(r["rejected"], 1)
        self.assertEqual(r["leaked"], 1)
        self.assertEqual(r["in_use"], 1)


if __name__ == "__main__":
    unittest.main()
