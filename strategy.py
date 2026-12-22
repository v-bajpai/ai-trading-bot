"""Decide what to do. No network and no model here, so it's easy to test."""

from dataclasses import dataclass
from math import floor

BUY, SELL, HOLD = "buy", "sell", "hold"


@dataclass(frozen=True)
class Rules:
    threshold: float = 0.3  # how strong the average mood must be
    min_headlines: int = 3  # one loud headline isn't enough
    cash_at_risk: float = 0.25  # share of cash used for one trade
    stop_loss: float = 0.05  # sell if the price drops 5%
    take_profit: float = 0.10  # sell if the price rises 10%

    def __post_init__(self):
        if not 0 < self.cash_at_risk <= 1:
            raise ValueError("cash_at_risk must be above 0 and at most 1")
        if not 0 < self.stop_loss < 1 or self.take_profit <= 0:
            raise ValueError("stop_loss and take_profit must be positive shares")


@dataclass(frozen=True)
class Decision:
    action: str
    reason: str
    mood: float = 0.0
    shares: int = 0
    stop_price: float = 0.0
    profit_price: float = 0.0


def decide(scores, price, cash, holding, rules=Rules()):
    """Turn headline scores into one decision. It never bets against a stock."""
    if len(scores) < rules.min_headlines:
        return Decision(HOLD, f"only {len(scores)} headlines")
    mood = sum(scores) / len(scores)

    if mood <= -rules.threshold:
        if holding:
            return Decision(SELL, "news turned bad", mood)
        return Decision(HOLD, "bad news, nothing to sell", mood)
    if mood < rules.threshold:
        return Decision(HOLD, "news is mixed", mood)
    if holding:
        return Decision(HOLD, "already holding", mood)

    shares = floor(cash * rules.cash_at_risk / price) if price > 0 else 0
    if shares < 1:
        return Decision(HOLD, "not enough cash for one share", mood)
    return Decision(
        BUY,
        "good news",
        mood,
        shares,
        round(price * (1 - rules.stop_loss), 2),
        round(price * (1 + rules.take_profit), 2),
    )
