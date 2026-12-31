import json
import unittest
from pathlib import Path

import labkit

impl = labkit.load_impl()
HERE = Path(__file__).resolve().parent


class Todo1(unittest.TestCase):
    def test_round(self):
        self.assertTrue(impl.score_round({"name": "R1", "score": 80, "gates": {"security": 3}})["passed"])
        r = impl.score_round({"name": "R2", "score": 85, "gates": {"safe fix": 2}})
        self.assertFalse(r["passed"])
        self.assertEqual(r["reasons"], ["gate below 3: safe fix"])
        self.assertEqual(impl.score_round({"name": "R3", "score": 60, "gates": {}})["reasons"], ["score below 70"])


class Todo2(unittest.TestCase):
    def test_consistency(self):
        claims = [{"key": "upgrade waves", "round": "R1", "value": "1, 2, 5, 10, 25"},
                  {"key": "upgrade waves", "round": "R3", "value": "2, 6, 16, 36, 60"},
                  {"key": "weights path", "round": "R1", "value": "signed"}, {"key": "weights path", "round": "R3", "value": "signed"}]
        r = impl.consistency(claims)
        self.assertEqual(r["inconsistent"], ["upgrade waves"])
        self.assertEqual(r["consistent"], ["weights path"])


class Todo3(unittest.TestCase):
    def test_loop(self):
        data = json.loads((HERE / "reference" / "loop.json").read_text())
        r = impl.loop_result(data["rounds"], data["claims"], data.get("staff_fours"))
        self.assertTrue(r["hire"], r)
        bad = json.loads(json.dumps(data))
        bad["rounds"][1]["gates"]["safe fix"] = 2
        self.assertFalse(impl.loop_result(bad["rounds"], bad["claims"])["hire"])


if __name__ == "__main__":
    unittest.main()
