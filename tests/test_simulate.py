import unittest

from simulate import replay

GOOD = [(0, 0.9), (1, 0.9), (2, 0.9)]


class ReplayTest(unittest.TestCase):
    def test_waits_for_three_headlines_then_buys(self):
        events, value = replay({"A": [100.0] * 5}, {"A": GOOD}, cash=1000)
        self.assertEqual([e["action"] for e in events], ["hold", "hold", "buy"])
        self.assertEqual(events[-1]["shares"], 2)
        self.assertEqual(value[-1], 1000)

    def test_stop_loss_and_profit_target(self):
        for last, reason, total in ((94.0, "stop loss", 988), (111.0, "profit target", 1022)):
            events, value = replay({"A": [100.0] * 3 + [last]}, {"A": GOOD}, cash=1000)
            self.assertEqual(events[-1]["reason"], reason)
            self.assertEqual(value[-1], total)

    def test_bad_news_sells(self):
        news = GOOD + [(3, -1), (4, -1), (5, -1), (6, -1), (7, -1), (8, -1)]
        events, _ = replay({"A": [100.0] * 9}, {"A": news}, cash=1000)
        self.assertEqual([e["action"] for e in events].count("sell"), 1)

    def test_only_recent_and_past_headlines_count(self):
        events, _ = replay({"A": [100.0] * 9}, {"A": GOOD + [(8, 0.9)]}, cash=1000, window=3)
        self.assertEqual(events[-1]["reason"], "only 1 headlines")
        self.assertIn("only 1", events[0]["reason"])


if __name__ == "__main__":
    unittest.main()
