import unittest

import labkit

impl = labkit.load_impl()


def task_spans(tid, duration, n=5):
    spans = [{"span_id": tid + "-root", "trace_id": tid, "parent": None, "end_s": 1}]
    for i in range(n):
        spans.append({"span_id": "%s-s%d" % (tid, i), "trace_id": tid, "parent": tid + "-root", "end_s": 1 + duration * (i + 1) / n})
    return spans


class Todo1(unittest.TestCase):
    def test_assembly(self):
        spans = task_spans("t1", 900)
        r = impl.assemble_traces(spans, 30)
        self.assertEqual(len(r["fragments"]), 5)
        self.assertEqual(r["complete"], 0)
        r = impl.assemble_traces(spans, 1200)
        self.assertEqual(r["fragments"], [])
        self.assertEqual(r["complete"], 1)
        self.assertEqual(r["total_traces"], 1)


class Todo2(unittest.TestCase):
    def test_sampling(self):
        traces = [{"error": True, "count": 100}, {"error": False, "count": 9900}]
        self.assertAlmostEqual(impl.span_metrics(traces, 0.05, "before")["error_rate"], 0.01)
        self.assertAlmostEqual(impl.span_metrics(traces, 0.05, "after")["error_rate"], 100 / 595)


class Todo3(unittest.TestCase):
    def test_costs(self):
        prices = {"m": {"input": 3.0, "output": 15.0}}
        tasks = [{"id": "a", "calls": [{"model": "m", "input_tokens": 100000, "output_tokens": 10000}], "tool_sequence": ["search", "read"]},
                 {"id": "b", "calls": [{"model": "m", "input_tokens": 1000000, "output_tokens": 100000}] * 10, "tool_sequence": ["retry"] * 25}]
        r = impl.task_costs(tasks, prices, 1.0)
        self.assertAlmostEqual(r["costs"]["a"], 0.45)
        self.assertEqual(r["over_budget"], ["b"])
        self.assertEqual(r["loops"], ["b"])


if __name__ == "__main__":
    unittest.main()
