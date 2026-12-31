import unittest

import labkit

impl = labkit.load_impl()

TOPO = {
    "gpus": {"a0": "node-a", "a1": "node-a", "a2": "node-a", "a3": "node-a",
             "b0": "node-b", "b1": "node-b", "c0": "node-c", "c1": "node-c"},
    "nvlink": [("a0", "a1"), ("a1", "a0"), ("a2", "a3")],
    "node_links": {("node-a", "node-b"): "rdma", ("node-a", "node-c"): "tcp"},
}


class Todo1(unittest.TestCase):
    def test_links(self):
        self.assertEqual(impl.link_bandwidth("a0", "a1", TOPO), 300)
        self.assertEqual(impl.link_bandwidth("a3", "a2", TOPO), 300)
        self.assertEqual(impl.link_bandwidth("a0", "a2", TOPO), 25)
        self.assertEqual(impl.link_bandwidth("a0", "b0", TOPO), 50)
        self.assertEqual(impl.link_bandwidth("a0", "c0", TOPO), 5)
        self.assertEqual(impl.link_bandwidth("b0", "c0", TOPO), 5)


class Todo2(unittest.TestCase):
    def test_ring(self):
        self.assertEqual(impl.collective_bandwidth(["a0", "a1"], TOPO), 300)
        self.assertEqual(impl.collective_bandwidth(["a0", "a1", "a2"], TOPO), 25)
        self.assertEqual(impl.collective_bandwidth(["a0", "c0"], TOPO), 5)
        self.assertEqual(impl.collective_bandwidth(["a0"], TOPO), 0)


class Todo3(unittest.TestCase):
    def test_best(self):
        self.assertEqual(impl.best_placement(2, ["a0", "a2", "a1"], TOPO), ["a0", "a1"])
        self.assertEqual(impl.best_placement(2, ["a0", "b0", "c0"], TOPO), ["a0", "b0"])
        self.assertEqual(impl.best_placement(3, ["a0"], TOPO), [])


if __name__ == "__main__":
    unittest.main()
