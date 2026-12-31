import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_success_after_failures(self):
        def act(attempt):
            if attempt < 3:
                raise RuntimeError("transient")
            return "done"
        r = impl.run_with_retries(act)
        self.assertTrue(r["ok"])
        self.assertEqual(r["attempts"], 3)
        self.assertEqual(r["result"], "done")
        self.assertAlmostEqual(r["elapsed"], 1 + 1 + 1 + 2 + 1)

    def test_max_attempts(self):
        def act(attempt):
            raise RuntimeError("always")
        r = impl.run_with_retries(act, max_attempts=3, deadline=1000)
        self.assertFalse(r["ok"])
        self.assertEqual(r["attempts"], 3)
        self.assertEqual(r["reason"], "max_attempts")

    def test_deadline(self):
        def act(attempt):
            raise RuntimeError("always")
        r = impl.run_with_retries(act, max_attempts=100, deadline=5)
        self.assertFalse(r["ok"])
        self.assertEqual(r["reason"], "deadline")
        self.assertLessEqual(r["elapsed"], 6)


class Todo2(unittest.TestCase):
    def test_once(self):
        store = {"applied": {}, "log": []}
        calls = []
        def effect():
            calls.append(1)
            return "promoted"
        self.assertEqual(impl.idempotent_apply(store, "promote-v2", effect), "promoted")
        self.assertEqual(impl.idempotent_apply(store, "promote-v2", effect), "promoted")
        self.assertEqual(len(calls), 1)
        self.assertEqual(store["log"], ["promote-v2"])


class Todo3(unittest.TestCase):
    def test_gate(self):
        self.assertEqual(impl.promotion_gate([{"step": "validate", "status": "Succeeded"}]), "PROMOTE")
        self.assertEqual(impl.promotion_gate([{"step": "validate", "status": "Failed"}]), "BLOCK")
        self.assertEqual(impl.promotion_gate([]), "BLOCK")
        self.assertEqual(impl.promotion_gate([{"step": "validate", "status": "Succeeded"}, {"step": "promote", "status": "Succeeded"}]), "ALREADY_PROMOTED")
        self.assertEqual(impl.promotion_gate([{"step": "validate", "status": "Succeeded"}, {"step": "validate", "status": "Failed"}]), "BLOCK")


if __name__ == "__main__":
    unittest.main()
