"""Replay a made-up trading week with the real model and the real rules.

The companies, headlines, and prices are invented. Prices follow a random walk
that knows nothing about the news, so the profit or loss here means nothing.
What it shows is how the bot reads headlines and what it decides.
"""

import json
import random
from pathlib import Path

from sentiment import MODEL, score_headlines
from strategy import BUY, SELL, decide

CASH = 10_000
DAYS = 5
STEPS_PER_DAY = 14  # every half hour from 9:30 to 16:00
NEWS_WINDOW = 3 * STEPS_PER_DAY  # the bot looks back three days
SEED = 2026

# company: (starting price, [(step, headline), ...])
COMPANIES = {
    "Harbor Robotics": (42.50, [
        (1, "Harbor Robotics to present at industry conference in March"),
        (5, "Analysts upgrade Harbor Robotics on strong warehouse demand"),
        (9, "Harbor Robotics quarterly profit rises 18 percent"),
        (13, "Harbor Robotics shares climb after contract win"),
        (20, "Harbor Robotics raises dividend as cash flow improves"),
        (27, "Harbor Robotics moves its head office to Baltimore"),
        (36, "Harbor Robotics recalls 400 machines over battery fault"),
        (41, "Harbor Robotics cuts forecast after recall"),
        (45, "Harbor Robotics shares slide as costs of recall grow"),
        (52, "Regulators open inquiry into Harbor Robotics battery fault"),
        (58, "Harbor Robotics warns of a loss this quarter"),
        (66, "Harbor Robotics appoints new chief safety officer"),
    ]),
    "Pinecrest Foods": (88.10, [
        (3, "Pinecrest Foods shares fall after weak earnings"),
        (7, "Pinecrest Foods names new head of marketing"),
        (12, "Pinecrest Foods closes two plants as losses widen"),
        (18, "Pinecrest Foods launches frozen breakfast line"),
        (25, "Pinecrest Foods sales beat expectations"),
        (31, "Pinecrest Foods returns to profit as costs fall"),
        (38, "Analysts raise price target for Pinecrest Foods"),
        (44, "Pinecrest Foods reports strong growth in online orders"),
        (50, "Pinecrest Foods expands margins for second month"),
        (57, "Pinecrest Foods to hold annual meeting in June"),
        (63, "Pinecrest Foods wins supply deal with national grocer"),
        (68, "Pinecrest Foods lifts full-year outlook"),
    ]),
    "Lumen Transit": (17.35, [
        (2, "Lumen Transit schedules annual shareholder meeting"),
        (8, "Lumen Transit profit rises on higher ridership"),
        (15, "Lumen Transit warns of rising fuel costs and lower margins"),
        (22, "Lumen Transit opens new office in Denver"),
        (28, "Lumen Transit ridership falls for third month"),
        (33, "Lumen Transit orders 50 electric buses"),
        (39, "Lumen Transit wins city contract worth 90 million dollars"),
        (47, "Lumen Transit drivers vote to strike"),
        (53, "Lumen Transit reaches deal with drivers"),
        (60, "Lumen Transit revenue grows 12 percent"),
        (64, "Lumen Transit upgraded on improving earnings"),
        (69, "Lumen Transit tests new ticket app"),
    ]),
}


def random_prices(start, steps, rng):
    prices = [start]
    for _ in range(steps - 1):
        prices.append(round(max(1.0, prices[-1] * (1 + rng.gauss(0, 0.013))), 2))
    return prices


def replay(prices, news, cash=CASH, window=NEWS_WINDOW):
    """Run the week. news maps a company to [(step, score), ...]."""
    steps = len(next(iter(prices.values())))
    held, events, value = {}, [], []

    def close(step, company, price, reason, mood=None):
        nonlocal cash
        lot = held.pop(company)
        cash += lot["shares"] * price
        events.append({"step": step, "company": company, "action": SELL, "price": price,
                       "shares": lot["shares"], "reason": reason, "mood": mood})

    for step in range(steps):
        for company in list(held):  # the orders that protect each buy
            price, lot = prices[company][step], held[company]
            if price <= lot["stop"]:
                close(step, company, price, "stop loss")
            elif price >= lot["profit"]:
                close(step, company, price, "profit target")
        for company, items in news.items():
            if not any(at == step for at, _ in items):
                continue
            scores = [score for at, score in items if step - window < at <= step]
            price = prices[company][step]
            d = decide(scores, price, cash, company in held)
            if d.action == SELL:
                close(step, company, price, d.reason, round(d.mood, 3))
                continue
            if d.action == BUY:
                cash -= d.shares * price
                held[company] = {"shares": d.shares, "stop": d.stop_price, "profit": d.profit_price}
            events.append({"step": step, "company": company, "action": d.action, "price": price,
                           "shares": d.shares, "reason": d.reason, "mood": round(d.mood, 3)})
        value.append(round(cash + sum(l["shares"] * prices[c][step] for c, l in held.items()), 2))
    return events, value


def explain(headline):
    """Score a headline, then see how the score moves when each word is removed."""
    words = headline.split()
    without = [" ".join(words[:i] + words[i + 1:]) for i in range(len(words))]
    full, *rest = score_headlines([headline, *without])
    return full, [[word, round(full - score, 3)] for word, score in zip(words, rest)]


def main():
    rng = random.Random(SEED)
    prices, news, companies = {}, {}, []
    for company, (start, items) in COMPANIES.items():
        prices[company] = random_prices(start, DAYS * STEPS_PER_DAY, rng)
        headlines = []
        for step, text in items:
            score, words = explain(text)
            headlines.append({"step": step, "score": round(score, 3), "words": words})
        news[company] = [(h["step"], h["score"]) for h in headlines]
        companies.append({"name": company, "prices": prices[company], "headlines": headlines})
    events, value = replay(prices, news)
    out = Path(__file__).parent / "docs" / "simulation.json"
    out.write_text(json.dumps({"model": MODEL, "cash": CASH, "steps_per_day": STEPS_PER_DAY, "window": NEWS_WINDOW,
                               "companies": companies, "events": events, "value": value},
                              separators=(",", ":")) + "\n")
    for c in companies:
        for h in c["headlines"]:
            print(f"{h['score']:+.2f}  {' '.join(w for w, _ in h['words'])}")
    for e in events:
        if e["action"] in (BUY, SELL):
            print(e["step"], e["company"], e["action"], e["shares"], "at", e["price"], "-", e["reason"])
    print(f"Account: {CASH:,} to {value[-1]:,.2f}")


if __name__ == "__main__":
    main()
