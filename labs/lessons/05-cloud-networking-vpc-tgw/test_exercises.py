import unittest

import labkit

impl = labkit.load_impl()

ROUTES = [
    {"cidr": "0.0.0.0/0", "target": "nat-gw"},
    {"cidr": "10.0.0.0/8", "target": "tgw"},
    {"cidr": "10.9.0.0/16", "target": "tgw-shared-services"},
    {"cidr": "10.1.0.0/16", "target": "local"},
]


class Todo1(unittest.TestCase):
    def test_longest(self):
        self.assertEqual(impl.lookup_route("10.9.4.5", ROUTES), "tgw-shared-services")
        self.assertEqual(impl.lookup_route("10.1.2.3", ROUTES), "local")
        self.assertEqual(impl.lookup_route("10.7.0.1", ROUTES), "tgw")
        self.assertEqual(impl.lookup_route("8.8.8.8", ROUTES), "nat-gw")

    def test_no_match(self):
        self.assertIsNone(impl.lookup_route("10.7.0.1", [{"cidr": "192.168.0.0/16", "target": "x"}]))


ATT = {"prod": "rt-prod", "shared": "rt-prod", "sandbox": "rt-sandbox"}
RTS = {"rt-prod": ["prod", "shared"], "rt-sandbox": ["sandbox", "shared"]}


class Todo2(unittest.TestCase):
    def test_allowed(self):
        self.assertTrue(impl.tgw_reachable("prod", "shared", ATT, RTS))
        self.assertTrue(impl.tgw_reachable("sandbox", "shared", ATT, RTS))

    def test_segmented(self):
        self.assertFalse(impl.tgw_reachable("sandbox", "prod", ATT, RTS))
        self.assertFalse(impl.tgw_reachable("prod", "sandbox", ATT, RTS))

    def test_unknown(self):
        self.assertFalse(impl.tgw_reachable("ghost", "prod", ATT, RTS))


class Todo3(unittest.TestCase):
    def test_overlaps(self):
        vpcs = [{"name": "prod", "cidr": "10.1.0.0/16"}, {"name": "sandbox", "cidr": "10.50.0.0/16"},
                {"name": "legacy", "cidr": "10.1.128.0/17"}, {"name": "shared", "cidr": "10.9.0.0/16"}]
        self.assertEqual(impl.find_overlaps(vpcs), [("legacy", "prod")])

    def test_none(self):
        self.assertEqual(impl.find_overlaps([{"name": "a", "cidr": "10.0.0.0/16"}, {"name": "b", "cidr": "10.1.0.0/16"}]), [])


if __name__ == "__main__":
    unittest.main()
