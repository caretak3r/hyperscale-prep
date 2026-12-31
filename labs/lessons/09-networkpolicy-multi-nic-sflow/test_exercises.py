import unittest

import labkit

impl = labkit.load_impl()

PODS = {
    "client": {"ns": "app", "labels": {"app": "client"}},
    "debug": {"ns": "app", "labels": {"app": "debug"}},
    "model": {"ns": "models", "labels": {"app": "model"}},
    "dns": {"ns": "kube-system", "labels": {"k8s-app": "kube-dns"}},
}
POLICIES = [
    {"ns": "models", "pod_selector": {"app": "model"}, "types": ["Ingress"],
     "ingress": [{"from_labels": {"app": "client"}, "ports": [8000]}]},
    {"ns": "app", "pod_selector": {"app": "client"}, "types": ["Egress"],
     "egress": [{"to_labels": {"app": "model"}, "ports": [8000]}, {"to_labels": {"k8s-app": "kube-dns"}, "ports": [53]}]},
]


def flow(src, dst, port, iface="eth0"):
    return {"src": src, "dst": dst, "port": port, "proto": "tcp", "iface": iface}


class Todo1(unittest.TestCase):
    def test_allowed(self):
        self.assertEqual(impl.np_verdict(flow("client", "model", 8000), POLICIES, PODS), "ALLOW")

    def test_ingress_denied(self):
        self.assertEqual(impl.np_verdict(flow("debug", "model", 8000), POLICIES, PODS), "DENY")

    def test_dns_allowed_by_carve_out(self):
        self.assertEqual(impl.np_verdict(flow("client", "dns", 53), POLICIES, PODS), "ALLOW")

    def test_egress_denied_without_rule(self):
        self.assertEqual(impl.np_verdict(flow("client", "dns", 80), POLICIES, PODS), "DENY")

    def test_unselected_allows(self):
        self.assertEqual(impl.np_verdict(flow("debug", "dns", 53), POLICIES, PODS), "ALLOW")


class Todo2(unittest.TestCase):
    def test_bypass(self):
        self.assertTrue(impl.rdma_bypass(flow("debug", "model", 8000, "net1"), POLICIES, PODS))
        self.assertFalse(impl.rdma_bypass(flow("debug", "model", 8000, "eth0"), POLICIES, PODS))
        self.assertFalse(impl.rdma_bypass(flow("client", "model", 8000, "net1"), POLICIES, PODS))


class Todo3(unittest.TestCase):
    def test_rate(self):
        self.assertEqual(impl.sflow_rate(100, 1000), 15625)
        self.assertEqual(impl.sflow_rate(0.001, 1000), 1)


if __name__ == "__main__":
    unittest.main()
