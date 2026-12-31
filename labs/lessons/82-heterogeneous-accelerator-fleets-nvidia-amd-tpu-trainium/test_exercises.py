import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_fp8(self):
        self.assertTrue(impl.fp8_compatible("E4M3FN", "E4M3FN", False))
        self.assertFalse(impl.fp8_compatible("E4M3FN", "E4M3FNUZ", False))
        self.assertTrue(impl.fp8_compatible("E4M3FN", "E4M3FNUZ", True))


POOLS = [{"name": "nvidia", "free": 2, "ready": True}, {"name": "amd", "free": 4, "ready": True},
         {"name": "tpu", "free": 0, "ready": True}]


class Todo2(unittest.TestCase):
    def test_first_certified(self):
        self.assertEqual(impl.place({"certified": ["amd", "tpu"], "session_pool": None}, POOLS), "amd")

    def test_session_pinned(self):
        self.assertEqual(impl.place({"certified": ["nvidia", "amd"], "session_pool": "amd"}, POOLS), "amd")
        self.assertIsNone(impl.place({"certified": ["nvidia", "tpu"], "session_pool": "tpu"}, POOLS))

    def test_none(self):
        self.assertIsNone(impl.place({"certified": ["tpu"], "session_pool": None}, POOLS))


class Todo3(unittest.TestCase):
    def test_cache(self):
        pool = {"needs_aot_cache": True, "compiler_version": "2.1"}
        self.assertTrue(impl.compile_cache_ready(pool, {"warm": True, "read_only": True, "compiler_version": "2.1"}))
        self.assertFalse(impl.compile_cache_ready(pool, {"warm": True, "read_only": True, "compiler_version": "2.2"}))
        self.assertFalse(impl.compile_cache_ready(pool, {"warm": True, "read_only": False, "compiler_version": "2.1"}))
        self.assertTrue(impl.compile_cache_ready({"needs_aot_cache": False}, {}))


class Todo4(unittest.TestCase):
    def test_isolation(self):
        self.assertTrue(impl.isolation_ok({"isolation": "mig"}, True))
        self.assertFalse(impl.isolation_ok({"isolation": "time-slicing"}, True))
        self.assertTrue(impl.isolation_ok({"isolation": "time-slicing"}, False))


if __name__ == "__main__":
    unittest.main()
