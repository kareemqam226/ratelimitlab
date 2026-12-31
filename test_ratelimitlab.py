import unittest

from ratelimitlab import FixedWindow, SlidingLog, TokenBucket, run, worst_window


def steady(rate, seconds, start=0.0):
    step = 1.0 / rate
    return [start + i * step for i in range(int(rate * seconds))]


class FixedWindowTest(unittest.TestCase):
    def test_allows_limit_inside_one_second(self):
        lim = FixedWindow(limit=10)
        self.assertEqual(run(lim, [0.0] * 10), (10, 0))

    def test_rejects_eleventh(self):
        lim = FixedWindow(limit=10)
        allowed, rejected = run(lim, [0.0] * 11)
        self.assertEqual((allowed, rejected), (10, 1))

    def test_resets_on_the_next_second(self):
        lim = FixedWindow(limit=10)
        run(lim, [0.0] * 10)
        self.assertTrue(lim.allow(1.0))

    def test_leaks_across_a_boundary(self):
        lim = FixedWindow(limit=10)
        stamps = [0.9] * 10 + [1.0] * 10
        lim = FixedWindow(limit=10)
        allowed = []
        for ts in stamps:
            if lim.allow(ts):
                allowed.append(ts)
        self.assertEqual(len(allowed), 20)
        self.assertEqual(worst_window(allowed), 20)


class SlidingLogTest(unittest.TestCase):
    def test_allows_limit_inside_one_second(self):
        lim = SlidingLog(limit=10)
        self.assertEqual(run(lim, [0.0] * 10), (10, 0))

    def test_rejects_eleventh(self):
        lim = SlidingLog(limit=10)
        allowed, rejected = run(lim, [0.0] * 11)
        self.assertEqual((allowed, rejected), (10, 1))

    def test_boundary_is_enforced(self):
        lim = SlidingLog(limit=10)
        allowed = []
        for ts in [0.9] * 10 + [1.0] * 10:
            if lim.allow(ts):
                allowed.append(ts)
        self.assertEqual(worst_window(allowed), 10)

    def test_forgets_old_hits(self):
        lim = SlidingLog(limit=10)
        run(lim, [0.0] * 10)
        self.assertTrue(lim.allow(1.01))
        self.assertLessEqual(lim.memory(), 10)


class TokenBucketTest(unittest.TestCase):
    def test_burst_up_to_capacity(self):
        lim = TokenBucket(rate=10, capacity=10)
        allowed, rejected = run(lim, [0.0] * 15)
        self.assertEqual((allowed, rejected), (10, 5))

    def test_refills_over_time(self):
        lim = TokenBucket(rate=10, capacity=10)
        run(lim, [0.0] * 10)
        self.assertFalse(lim.allow(0.05))
        self.assertTrue(lim.allow(0.1))

    def test_capacity_is_capped(self):
        lim = TokenBucket(rate=10, capacity=10)
        lim.allow(0.0)
        lim.allow(100.0)  # refill is capped at the capacity, not banked
        self.assertLessEqual(lim.memory(), 1)
        self.assertEqual(run(lim, [100.0] * 20)[0], 9)


class WorstWindowTest(unittest.TestCase):
    def test_counts_the_busiest_second(self):
        self.assertEqual(worst_window([0.0, 0.1, 0.2, 2.0]), 3)

    def test_empty_is_zero(self):
        self.assertEqual(worst_window([]), 0)


class TrafficTest(unittest.TestCase):
    def test_steady_traffic_at_the_limit_is_allowed(self):
        stamps = steady(10, 5)
        for cls in (FixedWindow, SlidingLog, TokenBucket):
            lim = cls(limit=10) if cls is not TokenBucket else cls(rate=10, capacity=10)
            allowed, rejected = run(lim, stamps)
            self.assertEqual(rejected, 0, cls.__name__)


if __name__ == "__main__":
    unittest.main()
