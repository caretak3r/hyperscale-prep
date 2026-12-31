import unittest

import labkit

impl = labkit.load_impl()

POLICY = {"allowed_hosts": ["api.internal", "tools.internal"], "proxy_required": True,
          "dns_allowed_hosts": ["egress-proxy.internal"], "metadata_ips": ["169.254.169.254", "fd00:ec2::254"]}


class Todo1(unittest.TestCase):
    def test_decisions(self):
        self.assertEqual(impl.egress_decision({"kind": "https", "host": "api.internal", "via_proxy": True}, POLICY)["decision"], "allow")
        self.assertEqual(impl.egress_decision({"kind": "https", "host": "api.internal", "via_proxy": False}, POLICY)["reason"], "direct")
        self.assertEqual(impl.egress_decision({"kind": "https", "host": "pastebin.example", "via_proxy": True}, POLICY)["reason"], "not_allowed")
        self.assertEqual(impl.egress_decision({"kind": "https", "host": "169.254.169.254", "via_proxy": False}, POLICY)["reason"], "metadata")
        self.assertEqual(impl.egress_decision({"kind": "dns", "host": "egress-proxy.internal"}, POLICY)["decision"], "allow")
        self.assertEqual(impl.egress_decision({"kind": "dns", "host": "evil.example"}, POLICY)["reason"], "dns")


class Todo2(unittest.TestCase):
    def test_findings(self):
        good = {"automount_service_account_token": False, "metadata_reachable": False, "run_as_root": False, "privileged": False,
                "read_only_root_fs": True, "runtime": "gvisor"}
        self.assertEqual(impl.sandbox_findings(good), [])
        bad = dict(good, automount_service_account_token=True, runtime="runc")
        self.assertEqual(impl.sandbox_findings(bad), ["service account token automounted", "weak runtime isolation"])


class Todo3(unittest.TestCase):
    def test_idempotent(self):
        ledger = {}
        calls = [{"tool": "refund", "idempotency_key": "k1", "side_effect": True},
                 {"tool": "refund", "idempotency_key": "k1", "side_effect": True},
                 {"tool": "refund", "idempotency_key": None, "side_effect": True},
                 {"tool": "lookup", "idempotency_key": None, "side_effect": False}]
        r = impl.execute_tool(calls, ledger)
        self.assertEqual([x["status"] for x in r], ["executed", "deduplicated", "rejected", "executed"])
        self.assertEqual(r[0]["result"], r[1]["result"])


if __name__ == "__main__":
    unittest.main()
