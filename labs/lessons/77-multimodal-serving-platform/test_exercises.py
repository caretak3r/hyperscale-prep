import unittest

import labkit

impl = labkit.load_impl()

POLICY = {"allowed_hosts": ["media.example.com"], "max_redirects": 0, "max_bytes": 10_000_000, "max_pixels": 4_000_000, "max_items": 4}


class Todo1(unittest.TestCase):
    def test_admit(self):
        self.assertTrue(impl.admit_media({"host": "media.example.com", "width": 1024, "height": 1024}, POLICY)["admitted"])
        r = impl.admit_media({"host": "169.254.169.254", "width": 8000, "height": 8000}, POLICY)
        self.assertFalse(r["admitted"])
        self.assertEqual(r["reasons"], ["host_not_allowed", "pixels"])
        self.assertEqual(impl.admit_media({"host": "media.example.com", "redirects": 1}, POLICY)["reasons"], ["redirect"])
        self.assertEqual(impl.admit_media({"items": 9}, POLICY)["reasons"], ["too_many_items"])


class Todo2(unittest.TestCase):
    def test_cache(self):
        reqs = [("a", "img1"), ("b", "img1"), ("a", "img1")]
        iso = impl.encoder_cache(reqs, 10, isolate_tenants=True)
        shared = impl.encoder_cache(reqs, 10, isolate_tenants=False)
        self.assertEqual(iso["cross_tenant_hits"], 0)
        self.assertEqual(shared["cross_tenant_hits"], 2)
        self.assertEqual(iso["misses"], 2)


class Todo3(unittest.TestCase):
    def test_capacity(self):
        r = impl.epd_capacity(10, 1, 20, 20000, 1100, 50, 2000, 200)
        self.assertEqual(r["encoder"], 1)
        self.assertEqual(r["prefill"], 1)
        self.assertEqual(r["decode"], 1)
        self.assertEqual(impl.epd_capacity(10, 0, 20, 20000, 1100, 50, 2000, 200)["encoder"], 0)
        more = impl.epd_capacity(10, 4, 20, 20000, 1100, 50, 2000, 200)
        self.assertGreater(more["prefill"], r["prefill"])


if __name__ == "__main__":
    unittest.main()
