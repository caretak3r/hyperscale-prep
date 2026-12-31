import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_headroom(self):
        certs = [{"name": "ok", "issued_at": 0, "expires_at": 3600}, {"name": "risk", "issued_at": 0, "expires_at": 3600},
                 {"name": "gone", "issued_at": 0, "expires_at": 1000}]
        r = impl.expiry_headroom(certs, 3000)
        self.assertEqual(r["ok"]["status"], "at_risk")
        r = impl.expiry_headroom(certs, 1000)
        self.assertEqual(r["ok"]["status"], "ok")
        self.assertEqual(r["risk"]["status"], "ok")
        self.assertEqual(impl.expiry_headroom(certs, 4000)["gone"]["status"], "expired")


class Todo2(unittest.TestCase):
    def test_reload(self):
        r = impl.simulate_rotation(4 * 3600, 3600, reloads=True)
        self.assertEqual(r["failure_steps"], 0)
        self.assertGreater(r["renewals"], 0)
        n = impl.simulate_rotation(4 * 3600, 3600, reloads=False)
        self.assertGreater(n["failure_steps"], 0)
        self.assertEqual(n["first_failure_s"], 3600)

    def test_outage(self):
        o = impl.simulate_rotation(4 * 3600, 3600, signing_outage=(1800, 3 * 3600))
        self.assertGreater(o["failed_renewals"], 0)
        self.assertGreater(o["failure_steps"], 0)


class Todo3(unittest.TestCase):
    def test_bundle(self):
        peers = [{"name": "a", "roots": ["old", "new"]}, {"name": "b", "roots": ["old"]}]
        r = impl.bundle_check(peers, ["old", "new"])
        self.assertEqual(r["failing"], ["b"])
        self.assertEqual(r["missing"]["b"], ["new"])


if __name__ == "__main__":
    unittest.main()
