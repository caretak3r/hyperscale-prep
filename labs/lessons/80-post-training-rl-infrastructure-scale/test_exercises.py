import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_goodput(self):
        self.assertAlmostEqual(impl.sync_goodput([1, 1, 2]), 4 / 6)
        self.assertAlmostEqual(impl.sync_goodput([5, 5]), 1.0)

    def test_empty(self):
        with self.assertRaises(ValueError):
            impl.sync_goodput([])


class Todo2(unittest.TestCase):
    def test_partial(self):
        ds = [1, 2, 3, 100]
        cut = labkit.percentile(ds, 50)
        expect = sum(min(d, cut) for d in ds) / (4 * cut)
        self.assertAlmostEqual(impl.partial_rollout_goodput(ds, 50), expect)
        self.assertGreater(impl.partial_rollout_goodput(ds, 50), impl.sync_goodput(ds))


class Todo3(unittest.TestCase):
    def test_staleness(self):
        self.assertTrue(impl.staleness_ok(10, 12, 2))
        self.assertFalse(impl.staleness_ok(10, 13, 2))

    def test_bad(self):
        with self.assertRaises(ValueError):
            impl.staleness_ok(5, 4, 2)


class Todo4(unittest.TestCase):
    def test_sync(self):
        self.assertAlmostEqual(impl.weight_sync_seconds(671, 300), 671 / 300)

    def test_zero(self):
        with self.assertRaises(ValueError):
            impl.weight_sync_seconds(10, 0)


class Todo5(unittest.TestCase):
    good = {"runtime_class": "gvisor", "egress": [], "read_only_root": True, "automount_sa_token": False,
            "node_pool": "cpu-sandbox", "bucket_iam": "none", "tests_mount_read_only": True, "env": ["TASK_ID"]}

    def test_good(self):
        self.assertEqual(impl.sandbox_violations(self.good), [])

    def test_bad(self):
        bad = dict(self.good, runtime_class="runc", egress=["0.0.0.0/0"], tests_mount_read_only=False,
                   env=["TASK_ID", "AWS_SECRET"], node_pool="gpu")
        self.assertEqual(impl.sandbox_violations(bad), ["egress", "node-pool", "runtime", "secret-env", "tests-writable"])


if __name__ == "__main__":
    unittest.main()
