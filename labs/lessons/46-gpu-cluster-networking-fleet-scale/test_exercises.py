import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_headroom(self):
        r = impl.ipam_headroom([{"node": "a", "block_size": 64, "used": 20, "leaked": 0},
                                {"node": "b", "block_size": 64, "used": 60, "leaked": 0},
                                {"node": "c", "block_size": 64, "used": 64, "leaked": 0},
                                {"node": "d", "block_size": 64, "used": 64, "leaked": 10}])
        self.assertEqual(r["a"]["status"], "ok")
        self.assertEqual(r["b"]["status"], "low")
        self.assertEqual(r["c"]["status"], "exhausted")
        self.assertEqual(r["d"]["usable_free"], 10)


class Todo2(unittest.TestCase):
    def test_paths(self):
        node = {"rdma_devices": 8, "ipc_lock_allowed": True, "same_numa": True, "mtu": 9000}
        self.assertEqual(impl.rdma_path({"requests_rdma": True, "needs_ipc_lock": True}, node)["transport"], "rdma")
        r = impl.rdma_path({"requests_rdma": True, "needs_ipc_lock": True}, dict(node, rdma_devices=0))
        self.assertEqual(r["transport"], "socket")
        self.assertIn("no RDMA device", r["reasons"])
        r = impl.rdma_path({"requests_rdma": True}, dict(node, same_numa=False, mtu=1500))
        self.assertEqual(r["reasons"], ["MTU below 9000", "cross-NUMA NIC"])


class Todo3(unittest.TestCase):
    def test_leaks(self):
        allocs = [{"ip": "10.0.0.5", "pod": "gone", "node": "a"}, {"ip": "10.0.0.3", "pod": "live", "node": "a"},
                  {"ip": "10.0.0.4", "pod": "gone2", "node": "b"}]
        self.assertEqual(impl.find_leaks(allocs, {"live"}), ["10.0.0.4", "10.0.0.5"])


if __name__ == "__main__":
    unittest.main()
