import json
import unittest
from pathlib import Path

import labkit

impl = labkit.load_impl()
HERE = Path(__file__).resolve().parent


class Todo1(unittest.TestCase):
    def test_rank(self):
        r = impl.rank_threats([{"id": "a", "likelihood": 2, "impact": 2}, {"id": "b", "likelihood": 4, "impact": 5}, {"id": "c", "likelihood": 3, "impact": 3}])
        self.assertEqual([x["id"] for x in r], ["b", "c", "a"])
        self.assertEqual([x["priority"] for x in r], ["critical", "high", "medium"])


class Todo2(unittest.TestCase):
    def test_boundaries(self):
        b = [{"id": "b1", "crosses": "identity"}, {"id": "b2", "crosses": "network"}, {"id": "b3", "crosses": "untrusted bytes"}]
        r = impl.boundary_coverage(b, [{"boundary": "b1", "control": "mTLS"}, {"boundary": "b1", "control": "SPIFFE"}, {"boundary": "b2", "control": "egress proxy"}])
        self.assertEqual(r["uncovered"], ["b3"])
        self.assertEqual(r["controls_per_boundary"]["b1"], 2)
        self.assertAlmostEqual(r["coverage"], 2 / 3)


class Todo3(unittest.TestCase):
    def test_review(self):
        m = json.loads((HERE / "reference" / "threat-model.json").read_text())
        r = impl.review_model(m)
        self.assertEqual(r["score"], 7, r)
        m["threats"][0].pop("detection")
        m["controls"].append({"boundary": "b1", "control": "copy weights only via ticket", "blocks_legitimate": True})
        r = impl.review_model(m)
        self.assertFalse(r["checks"]["detection planned"])
        self.assertFalse(r["checks"]["controls usable"])


if __name__ == "__main__":
    unittest.main()
