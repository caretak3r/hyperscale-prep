import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_loads(self):
        loads = impl.rank_loads({0: 10, 1: 30}, {0: [0], 1: [0, 1]})
        self.assertAlmostEqual(loads[0], 25)
        self.assertAlmostEqual(loads[1], 15)


class Todo2(unittest.TestCase):
    def test_imbalance(self):
        self.assertAlmostEqual(impl.imbalance({0: 10, 1: 30}), 1.5)
        self.assertAlmostEqual(impl.imbalance({0: 5, 1: 5}), 1.0)

    def test_empty(self):
        with self.assertRaises(ValueError):
            impl.imbalance({})


class Todo3(unittest.TestCase):
    def test_place(self):
        routing = {0: 100, 1: 10, 2: 10, 3: 10}
        p = impl.eplb_place(routing, 4, 2, 2)
        self.assertEqual(sum(len(v) for v in p.values()), 6)
        self.assertGreaterEqual(len(p[0]), 2)
        loads = impl.rank_loads(routing, p)
        base = impl.rank_loads(routing, {e: [e % 2] for e in range(4)})
        self.assertLess(impl.imbalance(loads), impl.imbalance(base))


class Todo4(unittest.TestCase):
    def test_overhead(self):
        self.assertAlmostEqual(impl.alltoall_overhead_ms(61, 100), 12.2)


if __name__ == "__main__":
    unittest.main()
