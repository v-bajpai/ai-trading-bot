"""Check the news once and act on it: python bot.py SPY"""

import argparse
import os
import sys

from sentiment import score_headlines
from strategy import BUY, HOLD, SELL, Decision, decide


def run(symbol, broker, days=3, trade=False, score=score_headlines):
    """Make one decision. Orders are only sent when trade is True."""
    holding = broker.holding(symbol)
    if not holding and broker.open_orders(symbol):
        return Decision(HOLD, "an earlier order is still open"), False

    headlines = broker.headlines(symbol, days)
    decision = decide(
        score(headlines), broker.price(symbol), broker.cash(), holding
    )
    if not trade or decision.action == HOLD:
        return decision, False
    if not broker.market_is_open():
        return Decision(HOLD, "the market is closed", decision.mood), False

    if decision.action == BUY:
        broker.buy(symbol, decision)
    elif decision.action == SELL:
        broker.sell_all(symbol)
    return decision, True


def main(argv=None):
    p = argparse.ArgumentParser(description="Trade a paper account on news mood.")
    p.add_argument("symbol", nargs="?", default="SPY", type=str.upper)
    p.add_argument("--days", type=int, default=3, help="days of news to read")
    p.add_argument("--trade", action="store_true", help="send orders (paper money)")
    args = p.parse_args(argv)

    from dotenv import load_dotenv

    load_dotenv()
    key, secret = os.getenv("ALPACA_API_KEY"), os.getenv("ALPACA_SECRET_KEY")
    if not key or not secret:
        sys.exit("Add your Alpaca paper keys to .env first. See .env.example.")

    from broker import PaperBroker

    decision, sent = run(args.symbol, PaperBroker(key, secret), args.days, args.trade)
    print(f"{args.symbol}: {decision.action} ({decision.reason})")
    print(f"News mood: {decision.mood:+.2f}")
    if decision.action == BUY:
        print(
            f"{decision.shares} shares, stop at {decision.stop_price}, "
            f"target {decision.profit_price}"
        )
    if decision.action != HOLD:
        print("Paper order sent." if sent else "Dry run. Add --trade to send it.")


if __name__ == "__main__":
    main()
