import unittest

import labkit

impl = labkit.load_impl()


def m(gr, tensor, dram, sm):
    return {"GR_ENGINE_ACTIVE": gr, "PIPE_TENSOR_ACTIVE": tensor, "DRAM_ACTIVE": dram, "SM_ACTIVE": sm}


class Todo1(unittest.TestCase):
    def test_classes(self):
        self.assertEqual(impl.classify_bottleneck(m(0.40, 0.30, 0.30, 0.40)), "host-bound")
        self.assertEqual(impl.classify_bottleneck(m(0.95, 0.75, 0.40, 0.95)), "compute-bound")
        self.assertEqual(impl.classify_bottleneck(m(0.95, 0.20, 0.85, 0.50)), "hbm-bound")
        self.assertEqual(impl.classify_bottleneck(m(0.95, 0.05, 0.10, 0.90)), "collective-straggler")
        self.assertEqual(impl.classify_bottleneck(m(0.80, 0.30, 0.50, 0.50)), "mixed")


class Todo2(unittest.TestCase):
    def test_ladder(self):
        self.assertTrue(impl.profiling_allowed("dcgm", "fleet"))
        self.assertFalse(impl.profiling_allowed("kineto", "fleet"))
        self.assertTrue(impl.profiling_allowed("kineto", "canary"))
        self.assertFalse(impl.profiling_allowed("ncu", "canary"))
        self.assertTrue(impl.profiling_allowed("ncu", "lab"))
        self.assertFalse(impl.profiling_allowed("magic", "lab"))


class Todo3(unittest.TestCase):
    def test_regression(self):
        self.assertTrue(impl.regression(20.0, 23.6, 0.10))
        self.assertFalse(impl.regression(20.0, 21.0, 0.10))


class Todo4(unittest.TestCase):
    def test_violations(self):
        cfg = {"restrict_profiling_to_admin": 0, "multi_tenant": True, "capabilities": ["CAP_SYS_ADMIN"],
               "host_pid": True, "start_profile_public": False}
        self.assertEqual(impl.profiling_config_violations(cfg), ["counters-unrestricted", "host-pid", "privileged-caps"])
        ok = {"restrict_profiling_to_admin": 1, "multi_tenant": True, "capabilities": [], "host_pid": False,
              "start_profile_public": False}
        self.assertEqual(impl.profiling_config_violations(ok), [])


if __name__ == "__main__":
    unittest.main()
