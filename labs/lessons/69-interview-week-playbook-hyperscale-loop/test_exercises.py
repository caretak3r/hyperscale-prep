import unittest

import labkit

impl = labkit.load_impl()

GOOD = [{"day": "D-7", "hours": 2, "new_material": True}, {"day": "D-6", "hours": 2.5, "new_material": True},
        {"day": "D-5", "hours": 2, "new_material": True}, {"day": "D-4", "hours": 2, "new_material": True},
        {"day": "D-3", "hours": 3, "new_material": False, "timed_rerun": True}, {"day": "D-2", "hours": 1.5},
        {"day": "D-1", "hours": 1}, {"day": "D-0", "hours": 0.5}]


class Todo1(unittest.TestCase):
    def test_week(self):
        self.assertTrue(impl.check_week(GOOD)["ok"], impl.check_week(GOOD))
        bad = [dict(d) for d in GOOD if d["day"] != "D-5"]
        for d in bad:
            if d["day"] == "D-1":
                d["hours"] = 4
                d["new_material"] = True
            if d["day"] == "D-3":
                d["timed_rerun"] = False
        f = impl.check_week(bad)["flags"]
        for x in ["D-1 has new material", "D-1 too heavy", "no timed re-run on D-3", "missing day D-5", "load not early"]:
            self.assertIn(x, f)


class Todo2(unittest.TestCase):
    def test_ledger(self):
        e = [{"claim": "upgrade waves", "value": "1, 2, 5, 10, 25", "source": "L45"},
             {"claim": "upgrade waves", "value": "2, 6, 16, 36, 60", "source": "L68"},
             {"claim": "TTFT SLO", "value": "1 s", "source": "L21"}, {"claim": "TTFT SLO", "value": "1 s", "source": "L62"}]
        r = impl.ledger_conflicts(e)
        self.assertEqual(r["conflicts"], ["upgrade waves"])
        self.assertEqual(r["consistent"], ["TTFT SLO"])


class Todo3(unittest.TestCase):
    def test_env(self):
        ok = {"camera": True, "microphone": True, "network_backup": True, "screen_share_clean": True}
        self.assertTrue(impl.env_check(ok)["ready"])
        r = impl.env_check(dict(ok, kubeconfig_on_screen=True, install_request=True))
        self.assertFalse(r["ready"])
        self.assertEqual(r["blockers"], ["kubeconfig on screen"])
        self.assertEqual(r["warnings"], ["install request: verify sender"])


if __name__ == "__main__":
    unittest.main()
