"""Everything that talks to Alpaca. It only ever uses the paper account."""

import time
from datetime import datetime, timedelta, timezone

from alpaca.common.exceptions import APIError
from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.historical.news import NewsClient
from alpaca.data.requests import NewsRequest, StockLatestTradeRequest
from alpaca.trading.client import TradingClient
from alpaca.trading.enums import OrderClass, OrderSide, QueryOrderStatus, TimeInForce
from alpaca.trading.requests import (
    GetOrdersRequest,
    MarketOrderRequest,
    StopLossRequest,
    TakeProfitRequest,
)


class PaperBroker:
    def __init__(self, key, secret):
        self.trading = TradingClient(key, secret, paper=True)
        self.prices = StockHistoricalDataClient(key, secret)
        self.news = NewsClient(key, secret)

    def market_is_open(self):
        return self.trading.get_clock().is_open

    def cash(self):
        return float(self.trading.get_account().cash)

    def price(self, symbol):
        # IEX is the feed that free accounts can use.
        request = StockLatestTradeRequest(symbol_or_symbols=symbol, feed="iex")
        return self.prices.get_stock_latest_trade(request)[symbol].price

    def holding(self, symbol):
        try:
            return float(self.trading.get_open_position(symbol).qty) > 0
        except APIError as error:
            if error.status_code == 404:
                return False
            raise

    def open_orders(self, symbol):
        request = GetOrdersRequest(status=QueryOrderStatus.OPEN, symbols=[symbol])
        return self.trading.get_orders(request)

    def headlines(self, symbol, days):
        start = datetime.now(timezone.utc) - timedelta(days=days)
        found = self.news.get_news(NewsRequest(symbols=symbol, start=start, limit=50))
        return list(dict.fromkeys(item.headline for item in found.data["news"]))

    def buy(self, symbol, decision):
        """Buy, with a stop loss and a profit target attached to the order."""
        return self.trading.submit_order(
            MarketOrderRequest(
                symbol=symbol,
                qty=decision.shares,
                side=OrderSide.BUY,
                time_in_force=TimeInForce.GTC,
                order_class=OrderClass.BRACKET,
                stop_loss=StopLossRequest(stop_price=decision.stop_price),
                take_profit=TakeProfitRequest(limit_price=decision.profit_price),
            )
        )

    def sell_all(self, symbol, wait=10):
        """Sell the whole position. Its stop and target must be cancelled first."""
        for order in self.open_orders(symbol):
            self.trading.cancel_order_by_id(order.id)
        deadline = time.monotonic() + wait
        while self.open_orders(symbol):
            if time.monotonic() > deadline:
                raise RuntimeError("Old orders are still open, so nothing was sold.")
            time.sleep(0.5)
        return self.trading.close_position(symbol)
