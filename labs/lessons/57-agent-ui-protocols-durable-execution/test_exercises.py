import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_streams(self):
        ev = [2, 4, 6, 8, 10, 12]
        r = impl.stream_lifetime(ev, 14, request_timeout_s=15)
        self.assertTrue(r["completed"])
        r = impl.stream_lifetime(ev + [20, 30], 40, request_timeout_s=15)
        self.assertEqual(r["reason"], "request timeout")
        self.assertEqual(r["ended_at"], 15)
        r = impl.stream_lifetime([2, 4], 120, idle_timeout_s=60)
        self.assertEqual(r["reason"], "idle timeout")
        self.assertEqual(r["ended_at"], 64)
        r = impl.stream_lifetime([2, 4], 120, idle_timeout_s=60, heartbeat_s=15)
        self.assertTrue(r["completed"])
        r = impl.stream_lifetime(ev, 14, buffering=True)
        self.assertEqual(r["max_delivery_delay_s"], 12)


class Todo2(unittest.TestCase):
    def test_resume(self):
        r = impl.resume_run(100, [37, 80], 10, durable=True)
        self.assertEqual(r["reexecuted"], 7)
        r = impl.resume_run(100, [37, 80], 10, durable=False)
        self.assertEqual(r["reexecuted"], 117)
        self.assertEqual(r["attempts"], 3)


class Todo3(unittest.TestCase):
    def test_connections(self):
        self.assertEqual(impl.connection_limit(7, "h1")["blocked"], 1)
        self.assertEqual(impl.connection_limit(7, "h2")["blocked"], 0)
        self.assertEqual(impl.connection_limit(7, "h1", multiplex=True)["blocked"], 0)


if __name__ == "__main__":
    unittest.main()
