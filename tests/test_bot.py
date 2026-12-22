import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bot import run
from strategy import BUY, HOLD, SELL, Rules, decide

GOOD, BAD, MIXED = [0.9, 0.8, 0.7], [-0.9, -0.8, -0.7], [0.9, -0.9, 0.1]


class FakeBroker:
    def __init__(self, holding=False, orders=(), is_open=True):
        self._holding, self._orders, self._open = holding, list(orders), is_open
        self.sent = []

    def holding(self, symbol): return self._holding
    def open_orders(self, symbol): return self._orders
    def market_is_open(self): return self._open
    def headlines(self, symbol, days): return ["a", "b", "c"]
    def price(self, symbol): return 100.0
    def cash(self): return 10_000.0
    def buy(self, symbol, decision): self.sent.append(("buy", symbol, decision.shares))
    def sell_all(self, symbol): self.sent.append(("sell", symbol))


class StrategyTests(unittest.TestCase):
    def test_good_news_buys_with_limits(self):
        d = decide(GOOD, 100, 10_000, False)
        self.assertEqual((d.action, d.shares, d.stop_price, d.profit_price), (BUY, 25, 95, 110))

    def test_never_spends_more_than_its_share(self):
        for price in (0.37, 3.33, 99.99, 2499, 2500):
            d = decide(GOOD, price, 10_000, False)
            self.assertLessEqual(d.shares * price, 2_500)

    def test_bad_news_sells_only_what_it_holds(self):
        self.assertEqual(decide(BAD, 100, 10_000, True).action, SELL)
        self.assertEqual(decide(BAD, 100, 10_000, False).action, HOLD)

    def test_reasons_to_hold(self):
        for scores, price, cash, holding in [
            (MIXED, 100, 10_000, False),
            (GOOD[:2], 100, 10_000, False),
            ([], 100, 10_000, True),
            (GOOD, 100, 10_000, True),
            (GOOD, 100, 50, False),
            (GOOD, 0, 10_000, False),
        ]:
            self.assertEqual(decide(scores, price, cash, holding).action, HOLD)

    def test_rules_reject_nonsense(self):
        for bad in ({"cash_at_risk": 1.5}, {"cash_at_risk": 0}, {"stop_loss": 1}, {"take_profit": 0}):
            with self.assertRaises(ValueError):
                Rules(**bad)


class RunTests(unittest.TestCase):
    def test_dry_run_sends_nothing(self):
        broker = FakeBroker()
        decision, sent = run("SPY", broker, score=lambda h: GOOD)
        self.assertEqual((decision.action, sent, broker.sent), (BUY, False, []))

    def test_trade_buys_and_sells(self):
        broker = FakeBroker()
        run("SPY", broker, trade=True, score=lambda h: GOOD)
        self.assertEqual(broker.sent, [("buy", "SPY", 25)])
        broker = FakeBroker(holding=True, orders=["stop", "target"])
        run("SPY", broker, trade=True, score=lambda h: BAD)
        self.assertEqual(broker.sent, [("sell", "SPY")])

    def test_waits_when_closed_or_already_ordered(self):
        for broker in (FakeBroker(is_open=False), FakeBroker(orders=["buy"])):
            decision, sent = run("SPY", broker, trade=True, score=lambda h: GOOD)
            self.assertEqual((decision.action, sent, broker.sent), (HOLD, False, []))


if __name__ == "__main__":
    unittest.main()
