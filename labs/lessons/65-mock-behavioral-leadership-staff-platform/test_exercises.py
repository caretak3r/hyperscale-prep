import json
import unittest
from pathlib import Path

import labkit

impl = labkit.load_impl()
HERE = Path(__file__).resolve().parent


class Todo1(unittest.TestCase):
    def test_story(self):
        stories = json.loads((HERE / "reference" / "stories.json").read_text())
        r = impl.check_story(stories[0])
        self.assertTrue(r["complete"], r)
        bad = dict(stories[0], result="", i_statements=0)
        r = impl.check_story(bad)
        self.assertIn("result", r["missing"])
        self.assertEqual(r["ownership"], "weak")
        self.assertFalse(r["complete"])


class Todo2(unittest.TestCase):
    def test_length(self):
        s = {"situation": " ".join(["w"] * 100), "task": " ".join(["w"] * 50), "action": " ".join(["w"] * 150), "result": " ".join(["w"] * 60), "learning": " ".join(["w"] * 30)}
        r = impl.story_length(s)
        self.assertEqual(r["words"], 390)
        self.assertEqual(r["minutes"], 3.0)
        self.assertEqual(r["verdict"], "ok")
        self.assertEqual(impl.story_length({"situation": "short"})["verdict"], "too short")
        self.assertEqual(impl.story_length({"action": " ".join(["w"] * 700)})["verdict"], "too long")


class Todo3(unittest.TestCase):
    def test_score(self):
        self.assertTrue(impl.score_behavioral({"structure": 3, "ownership": 4, "impact": 3, "leadership": 3, "reflection": 3})["pass"])
        r = impl.score_behavioral({"structure": 4, "ownership": 4, "impact": 4, "leadership": 4, "reflection": 1})
        self.assertFalse(r["pass"])
        self.assertIn("dimension scored 1: reflection", r["reasons"])


if __name__ == "__main__":
    unittest.main()
