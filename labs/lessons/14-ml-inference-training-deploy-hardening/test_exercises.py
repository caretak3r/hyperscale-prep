import unittest

import labkit

impl = labkit.load_impl()

GOOD = {"kind": "Deployment", "namespace": "model-serving", "image": "reg/serve@sha256:1", "image_signed": True,
        "model_ref": "reg/model@sha256:2", "model_signed": True, "privileged": False, "host_path": False, "run_as_non_root": True}


class Todo1(unittest.TestCase):
    def test_good(self):
        self.assertEqual(impl.admit_workload(dict(GOOD)), [])

    def test_cronjob_checked(self):
        w = dict(GOOD, kind="CronJob", model_ref="reg/model:latest", model_signed=False)
        r = impl.admit_workload(w)
        self.assertIn("model not pinned", r)
        self.assertIn("unsigned model", r)

    def test_security(self):
        r = impl.admit_workload(dict(GOOD, privileged=True, host_path=True, run_as_non_root=False, image_signed=False))
        for x in ("privileged", "hostPath", "not runAsNonRoot", "unsigned image"):
            self.assertIn(x, r)


SERVE_NODE = {"labels": {"pool": "serve"}, "taints": ["workload=serve:NoSchedule"]}
TRAIN_NODE = {"labels": {"pool": "train"}, "taints": ["workload=train:NoSchedule"]}


class Todo2(unittest.TestCase):
    def test_ok(self):
        pod = {"workload": "serve", "node_selector": {"pool": "serve"}, "tolerations": ["workload=serve:NoSchedule"]}
        self.assertTrue(impl.pool_ok(pod, SERVE_NODE))

    def test_wrong_pool(self):
        pod = {"workload": "train", "node_selector": {"pool": "train"}, "tolerations": ["workload=train:NoSchedule"]}
        self.assertFalse(impl.pool_ok(pod, SERVE_NODE))

    def test_missing_selector(self):
        pod = {"workload": "serve", "node_selector": {}, "tolerations": ["workload=serve:NoSchedule"]}
        self.assertFalse(impl.pool_ok(pod, SERVE_NODE))

    def test_train_on_serve_with_toleration(self):
        pod = {"workload": "train", "node_selector": {}, "tolerations": ["workload=serve:NoSchedule"]}
        self.assertFalse(impl.pool_ok(pod, SERVE_NODE))


RULES = [{"host": "weights.internal", "action": "allow"}, {"host": "*.huggingface.co", "action": "deny"}, {"host": "*.internal", "action": "allow"}]


class Todo3(unittest.TestCase):
    def test_rules(self):
        self.assertEqual(impl.egress_allowed("weights.internal", RULES), "ALLOW")
        self.assertEqual(impl.egress_allowed("cdn-lfs.huggingface.co", RULES), "DENY")
        self.assertEqual(impl.egress_allowed("metrics.internal", RULES), "ALLOW")
        self.assertEqual(impl.egress_allowed("example.com", RULES), "DENY")


if __name__ == "__main__":
    unittest.main()
