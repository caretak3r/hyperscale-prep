import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_ratio(self):
        self.assertAlmostEqual(impl.queue_wait_slo_ratio([10, 120, 121, 5], 120), 0.75)

    def test_empty(self):
        with self.assertRaises(ValueError):
            impl.queue_wait_slo_ratio([], 120)


class Todo2(unittest.TestCase):
    def test_backlog(self):
        self.assertEqual(impl.backlog_node_seconds(4, 155), 620)


class Todo3(unittest.TestCase):
    def test_desired(self):
        self.assertEqual(impl.desired_nodes(10, 30, 155, 300), 36)
        self.assertEqual(impl.desired_nodes(0, 20, 155, 300), 20)

    def test_bad_target(self):
        with self.assertRaises(ValueError):
            impl.desired_nodes(1, 1, 155, 0)


class Todo4(unittest.TestCase):
    def test_compatible(self):
        a = {"width": 1024, "height": 1024, "lora": None}
        self.assertTrue(impl.compatible(a, dict(a)))
        self.assertFalse(impl.compatible(a, {"width": 768, "height": 1024, "lora": None}))
        self.assertFalse(impl.compatible(a, {"width": 1024, "height": 1024, "lora": "x"}))


class Todo5(unittest.TestCase):
    job = {"owner": "tenant-a", "expires_at": 2000, "safety": "passed"}

    def test_owner_ok(self):
        self.assertEqual(impl.authorize_download(self.job, "tenant-a", 1000), "ok")

    def test_other_tenant(self):
        self.assertEqual(impl.authorize_download(self.job, "tenant-b", 1000), "denied")

    def test_expired(self):
        self.assertEqual(impl.authorize_download(self.job, "tenant-a", 2000), "denied")

    def test_blocked_and_missing(self):
        self.assertEqual(impl.authorize_download(dict(self.job, safety="blocked"), "tenant-a", 1000), "denied")
        j = dict(self.job)
        del j["safety"]
        self.assertEqual(impl.authorize_download(j, "tenant-a", 1000), "denied")


if __name__ == "__main__":
    unittest.main()
