import unittest

import labkit

impl = labkit.load_impl()

GATES = {"HPAConfigurableTolerance": {"locked_from": 37, "default": True}, "ImageVolume": {"locked_from": 36, "default": True}}


class Todo1(unittest.TestCase):
    def test_locked(self):
        comps = [{"name": "kube-controller-manager-a", "version": 37, "flags": {"HPAConfigurableTolerance": False}},
                 {"name": "kubelet-b", "version": 36, "flags": {"HPAConfigurableTolerance": False}},
                 {"name": "kubelet-c", "version": 37, "flags": {}}]
        r = impl.locked_gates(comps, GATES)
        self.assertEqual(r["failing"], ["kube-controller-manager-a"])
        self.assertEqual(r["reasons"]["kube-controller-manager-a"], ["gate HPAConfigurableTolerance locked since 1.37"])
        self.assertEqual(r["ok"], ["kubelet-b", "kubelet-c"])


class Todo2(unittest.TestCase):
    def test_skew(self):
        comps = [{"name": "kubelet-1", "kind": "kubelet", "minor": 34}, {"name": "kubelet-2", "kind": "kubelet", "minor": 33},
                 {"name": "kcm", "kind": "controller-manager", "minor": 35}, {"name": "kubectl", "kind": "kubectl", "minor": 38}]
        r = impl.skew_check(37, comps)
        self.assertEqual(r["violations"], ["kcm", "kubelet-2"])
        self.assertEqual(r["details"]["kubelet-2"], "too far behind")


class Todo3(unittest.TestCase):
    def test_waves(self):
        r = impl.plan_waves(120, [1, 2, 5, 10, 25, "rest"], 2, 3, 60)
        self.assertEqual([p["clusters"] for p in r["plan"]], [1, 2, 5, 10, 25, 77])
        self.assertEqual(r["total_days"], 6 * 2 + 5 * 3)
        self.assertTrue(r["fits"])
        self.assertFalse(impl.plan_waves(120, [1, 2, 5, 10, 25, "rest"], 2, 3, 20)["fits"])


if __name__ == "__main__":
    unittest.main()
