"""Check what would be sent to Alpaca, without a network or an account."""

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from alpaca.common.exceptions import APIError

from broker import PaperBroker
from strategy import decide


class BrokerTests(unittest.TestCase):
    def setUp(self):
        self.broker = PaperBroker("test", "test")
        self.address = str(self.broker.trading._base_url.value)
        self.broker.trading = self.api = Mock()

    def test_uses_the_paper_account(self):
        self.assertIn("paper-api", self.address)

    def test_buy_carries_its_stop_and_target(self):
        self.broker.buy("SPY", decide([0.9] * 3, 100, 10_000, False))
        order = self.api.submit_order.call_args.args[0].to_request_fields()
        self.assertEqual((order["symbol"], order["qty"], order["side"]), ("SPY", 25, "buy"))
        self.assertEqual(order["order_class"], "bracket")
        self.assertEqual(order["stop_loss"]["stop_price"], 95)
        self.assertEqual(order["take_profit"]["limit_price"], 110)

    def test_sell_cancels_old_orders_first(self):
        self.api.get_orders.side_effect = [[SimpleNamespace(id="1"), SimpleNamespace(id="2")], []]
        self.broker.sell_all("SPY")
        names = [call[0] for call in self.api.method_calls if call[0] != "get_orders"]
        self.assertEqual(names, ["cancel_order_by_id", "cancel_order_by_id", "close_position"])

    def test_sell_stops_if_orders_will_not_cancel(self):
        self.api.get_orders.return_value = [SimpleNamespace(id="1")]
        with self.assertRaises(RuntimeError):
            self.broker.sell_all("SPY", wait=0)
        self.api.close_position.assert_not_called()

    def test_only_a_missing_position_means_not_holding(self):
        def error(code):
            return APIError("{}", SimpleNamespace(response=SimpleNamespace(status_code=code)))

        self.api.get_open_position.side_effect = error(404)
        self.assertFalse(self.broker.holding("SPY"))
        self.api.get_open_position.side_effect = error(500)
        with self.assertRaises(APIError):
            self.broker.holding("SPY")


if __name__ == "__main__":
    unittest.main()
