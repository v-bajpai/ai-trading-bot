# AI Trading Bot

Reads the latest headlines about a stock, works out the mood with FinBERT, and trades on it with fake money.

![The project page, showing a replayed week of headlines, trades, and the mood gauge](docs/cover.jpg)

**[Open the live page](https://v-bajpai.github.io/ai-trading-bot/)** to:

- watch the bot trade through a made-up week, with the words that moved each score highlighted
- write your own headline and have FinBERT score it inside your browser

> This is a learning project, not financial advice. It only connects to Alpaca's paper account, so no real money is ever used. It hasn't been tested for profit.

## How it works

1. **Get the news.** `broker.py` asks Alpaca for the last three days of headlines.
2. **Score it.** `sentiment.py` runs each headline through [FinBERT](https://huggingface.co/ProsusAI/finbert), using Hugging Face Transformers and PyTorch. Scores go from -1 (bad) to 1 (good).
3. **Decide.** `strategy.py` averages the scores. Above 0.3 it buys, below -0.3 it sells what it holds, and in between it does nothing.
4. **Trade.** Each buy uses at most a quarter of the cash. It comes with an order to sell if the price drops 5% or rises 10%.

## Try it without an account

```bash
pip install -r requirements.txt
```

```bash
python simulate.py
```

This replays the week shown on the page. The model and the decisions are real. The companies, headlines, and prices are made up. The prices are random and ignore the news, so the result says nothing about profit. In this run the bot lost $319.21 of its $10,000.

The first run downloads FinBERT, which is about 440 MB.

## Connect it to Alpaca

1. Make a free [Alpaca](https://alpaca.markets/) account and create **paper trading** keys.
2. Copy `.env.example` to `.env` and put your keys in it. Git ignores that file, so your keys stay on your computer.
3. See what it would do:

```bash
python bot.py SPY
```

4. Send the order to your paper account:

```bash
python bot.py SPY --trade
```

The bot makes one decision each time you run it.

## Tests

```bash
python -m unittest discover -s tests
```

They use a stand-in for Alpaca, so they need no keys.

## What to know

- FinBERT gets some headlines wrong. In the replay, "drivers vote to strike" scores about 0.
- To find the words that mattered, the bot removes each one and scores the headline again. That's a rough guide, not a full explanation.
- The browser uses a [smaller version of FinBERT](https://huggingface.co/Xenova/finbert), so its scores can differ a little from Python's.
- News is often already in the price by the time a headline is out.
- It never bets against a stock. Bad news only makes it sell.

The idea comes from Nicholas Renotte's video, [How to Code a AI Trading bot](https://www.youtube.com/watch?v=c9OjEThuJjY). The code here is my own version.
