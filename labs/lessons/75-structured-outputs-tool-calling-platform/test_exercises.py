import unittest

import labkit

impl = labkit.load_impl()

SCHEMA = {"name": str, "replicas": int, "healthy": bool}
TOOLS = {"scale": {"name": str, "replicas": int}}


class Todo1(unittest.TestCase):
    def test_valid(self):
        self.assertTrue(impl.valid_json_for_schema('{"name": "web", "replicas": 3, "healthy": true}', SCHEMA)["valid"])
        self.assertEqual(impl.valid_json_for_schema('{"name": "web", "replicas": 3', SCHEMA, "length")["reason"], "truncated")
        self.assertEqual(impl.valid_json_for_schema('not json', SCHEMA)["reason"], "not json")
        self.assertEqual(impl.valid_json_for_schema('[1, 2]', SCHEMA)["reason"], "not object")
        self.assertEqual(impl.valid_json_for_schema('{"name": "web"}', SCHEMA)["reason"], "missing fields")
        self.assertEqual(impl.valid_json_for_schema('{"name": "web", "replicas": 3, "healthy": true, "x": 1}', SCHEMA)["reason"], "extra fields")
        self.assertEqual(impl.valid_json_for_schema('{"name": "web", "replicas": true, "healthy": true}', SCHEMA)["reason"], "wrong type")


class Todo2(unittest.TestCase):
    def test_cache(self):
        r = impl.grammar_cache(["a", "b", "a", "b"], 4)
        self.assertEqual((r["hits"], r["misses"], r["evictions"]), (2, 2, 0))
        r = impl.grammar_cache(["a", "b", "c", "a"], 2)
        self.assertEqual(r["misses"], 4)
        self.assertEqual(r["evictions"], 2)


class Todo3(unittest.TestCase):
    def test_classify(self):
        self.assertEqual(impl.classify_tool_call({"tool_calls": [{"name": "scale", "arguments": '{"name": "web", "replicas": 3}'}]}, TOOLS), "parsed")
        self.assertEqual(impl.classify_tool_call({"tool_calls": [{"name": "scale", "arguments": '{"name": "web"}'}]}, TOOLS), "invalid_args")
        self.assertEqual(impl.classify_tool_call({"content": '<tool_call>{"name": "scale"}</tool_call>'}, TOOLS), "leaked")
        self.assertEqual(impl.classify_tool_call({"content": "Pods are the smallest unit."}, TOOLS), "no_call")
        self.assertEqual(impl.classify_tool_call({"tool_calls": [{"name": "scale", "arguments": "{}"}], "finish_reason": "length"}, TOOLS), "truncated")


if __name__ == "__main__":
    unittest.main()
