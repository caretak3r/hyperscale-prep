import unittest

import labkit

impl = labkit.load_impl()

T = {"kernel": "6.5.0", "driver": "550.90", "fabric_manager": "550.90", "os_image": "gpu-os-2026.11"}


class Todo1(unittest.TestCase):
    def test_drift(self):
        nodes = [dict(T, name="a"), dict(T, name="b", kernel="6.8.0"), dict(T, name="c", driver="535.183", os_image="gpu-os-2026.09")]
        r = impl.tuple_drift(nodes, T)
        self.assertEqual(r["drifted"], ["b", "c"])
        self.assertEqual(r["by_field"], {"kernel": 1, "driver": 1, "os_image": 1})
        self.assertAlmostEqual(r["drift_ratio"], 2 / 3)


N = {"kernel": "6.5.0", "module_vermagic": "6.5.0", "module_signed": True, "secure_boot": True, "key_enrolled": True,
     "fabric_manager_version": "550.90", "driver": "550.90"}


class Todo2(unittest.TestCase):
    def test_ok(self):
        self.assertEqual(impl.module_check(N), {"gpus_available": True, "problems": []})

    def test_mismatch(self):
        r = impl.module_check(dict(N, kernel="6.8.0"))
        self.assertFalse(r["gpus_available"])
        self.assertIn("vermagic mismatch", r["problems"])

    def test_secure_boot(self):
        r = impl.module_check(dict(N, key_enrolled=False))
        self.assertIn("unsigned module blocked", r["problems"])

    def test_fm(self):
        r = impl.module_check(dict(N, fabric_manager_version="535.183"))
        self.assertTrue(r["gpus_available"])
        self.assertEqual(r["problems"], ["fabric manager mismatch"])


class Todo3(unittest.TestCase):
    def test_plan(self):
        nodes = [{"name": "a", "job": None, "job_remaining_min": 0}, {"name": "b", "job": "train-1", "job_remaining_min": 30},
                 {"name": "c", "job": "train-2", "job_remaining_min": 600}]
        self.assertEqual([x["action"] for x in impl.plan_wave(nodes, 60)], ["upgrade_now", "wait_for_job", "checkpoint_and_drain"])


if __name__ == "__main__":
    unittest.main()
