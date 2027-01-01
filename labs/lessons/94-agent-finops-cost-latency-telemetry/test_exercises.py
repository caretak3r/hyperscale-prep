import unittest

import labkit
from scenarios import EVENTS, TRAINING, inf

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_dedupe(self):
        self.assertEqual(impl.dedupe(EVENTS + [dict(EVENTS[0])]), EVENTS)

    def test_retry(self):
        retry = inf("run-a/1/2", "tenant-a", "case-1", 300)
        self.assertEqual(len(impl.dedupe([EVENTS[0], retry])), 2)

    def test_conflict(self):
        with self.assertRaises(ValueError):
            impl.dedupe([EVENTS[0], dict(EVENTS[0], tenant="tenant-b")])


class Todo2(unittest.TestCase):
    def test_allocate(self):
        self.assertEqual(impl.allocate(15000, 3000, EVENTS),
                         {"tenant-a": 7200, "tenant-b": 3600, "tenant-c": 1200, "__idle__": 3000})

    def test_cached(self):
        events = [inf("1", "a", "c", 0, inp=100, cached=100), inf("2", "b", "c", 0, inp=10)]
        self.assertEqual(impl.allocate(200, 0, events), {"a": 100, "b": 100, "__idle__": 0})

    def test_rounding_and_idle(self):
        events = [inf(str(i), t, "c", 1) for i, t in enumerate(["c", "b", "a"])]
        self.assertEqual(impl.allocate(5, 0, events), {"a": 2, "b": 2, "c": 1, "__idle__": 0})
        self.assertEqual(impl.allocate(500, 100, []), {"__idle__": 500})

    def test_invalid(self):
        with self.assertRaises(ValueError):
            impl.allocate(100, 101, EVENTS)
        with self.assertRaises(ValueError):
            impl.allocate(100, 0, [inf("1", "a", "c", 1, inp=1, cached=2)])
        with self.assertRaises(ValueError):
            impl.allocate(100, 0, [inf("1", "a", "c", -1)])


class Todo3(unittest.TestCase):
    def test_training(self):
        self.assertEqual(impl.training_cost(TRAINING, 1200), 30000)
        self.assertEqual(impl.training_cost([], 0), 0)

    def test_negative(self):
        with self.assertRaises(ValueError):
            impl.training_cost([{"gpus": -1, "hours": 1, "cents_per_gpu_hour": 1}], 0)


class Todo4(unittest.TestCase):
    def test_cost(self):
        self.assertEqual(impl.cost_per_resolved({"a": 600, "failed": 400}, ["x", "y", "x"]), 500)

    def test_zero(self):
        self.assertIsNone(impl.cost_per_resolved({"failed": 400}, []))


class Todo5(unittest.TestCase):
    def test_own(self):
        self.assertEqual(impl.tenant_view("a", "a", {"a": 10, "b": 20}), {"tenant": "a", "cents": 10})
        self.assertEqual(impl.tenant_view("c", "c", {"a": 10}), {"tenant": "c", "cents": 0})

    def test_denied(self):
        for auth, req in (("a", "b"), ("", ""), ("__idle__", "__idle__")):
            with self.assertRaises(PermissionError):
                impl.tenant_view(auth, req, {"a": 10, "b": 20})
