import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_local_pref_wins(self):
        paths = [{"name": "dx", "local_pref": 100, "as_path": [65001], "up": True},
                 {"name": "vpn", "local_pref": 200, "as_path": [65002, 65003], "up": True}]
        self.assertEqual(impl.best_path(paths), "vpn")

    def test_as_path_tiebreak(self):
        paths = [{"name": "dx", "local_pref": 100, "as_path": [65001], "up": True},
                 {"name": "vpn", "local_pref": 100, "as_path": [65002, 65003], "up": True}]
        self.assertEqual(impl.best_path(paths), "dx")

    def test_down_ignored(self):
        paths = [{"name": "dx", "local_pref": 300, "as_path": [65001], "up": False},
                 {"name": "vpn", "local_pref": 100, "as_path": [65002], "up": True}]
        self.assertEqual(impl.best_path(paths), "vpn")
        self.assertIsNone(impl.best_path([{"name": "dx", "local_pref": 1, "as_path": [], "up": False}]))


class Todo2(unittest.TestCase):
    def test_filter(self):
        r = impl.prefix_filter(["10.20.0.0/16", "10.20.5.0/24", "0.0.0.0/0", "192.168.0.0/16", "10.0.0.0/8"], ["10.20.0.0/16"])
        self.assertEqual(r["accepted"], ["10.20.0.0/16", "10.20.5.0/24"])
        self.assertEqual(r["rejected"], ["0.0.0.0/0", "192.168.0.0/16", "10.0.0.0/8"])


class Todo3(unittest.TestCase):
    def test_ok(self):
        r = impl.nat_ports(1, 10000)
        self.assertEqual(r["capacity"], 64512)
        self.assertFalse(r["exhausted"])
        self.assertEqual(r["needed_ips"], 1)

    def test_exhausted(self):
        r = impl.nat_ports(1, 70000)
        self.assertTrue(r["exhausted"])
        self.assertEqual(r["needed_ips"], 2)

    def test_headroom(self):
        r = impl.nat_ports(2, 110000)
        self.assertFalse(r["exhausted"])
        self.assertEqual(r["needed_ips"], 3)


if __name__ == "__main__":
    unittest.main()
