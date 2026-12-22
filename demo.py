"""Run the real model on made-up headlines. No Alpaca account needed."""

import json
from dataclasses import asdict
from pathlib import Path

from sentiment import MODEL, score_headlines
from strategy import decide

EXAMPLES = [
    ("Harbor Robotics", 42.50, False, [
        "Harbor Robotics raises full-year forecast after record quarter",
        "Analysts upgrade Harbor Robotics on strong warehouse demand",
        "Harbor Robotics wins three-year contract with major retailer",
        "Harbor Robotics to present at industry conference in March",
    ]),
    ("Pinecrest Foods", 88.10, True, [
        "Pinecrest Foods recalls frozen meals as losses widen",
        "Pinecrest Foods shares fall after weak earnings",
        "Regulators open inquiry into Pinecrest Foods accounting",
        "Pinecrest Foods names new head of marketing",
    ]),
    ("Lumen Transit", 17.35, False, [
        "Lumen Transit profit rises on higher ridership",
        "Lumen Transit warns of rising fuel costs and lower margins",
        "Lumen Transit schedules annual shareholder meeting",
        "Lumen Transit opens new office in Denver",
    ]),
]
CASH = 10_000


def main():
    results = []
    for company, price, holding, headlines in EXAMPLES:
        scores = score_headlines(headlines)
        decision = decide(scores, price, CASH, holding)
        results.append({
            "company": company,
            "price": price,
            "holding": holding,
            "headlines": [
                {"text": t, "score": round(s, 3)} for t, s in zip(headlines, scores)
            ],
            "decision": asdict(decision),
        })
        print(f"\n{company}: {decision.action} ({decision.reason}), mood {decision.mood:+.2f}")
        for text, s in zip(headlines, scores):
            print(f"  {s:+.2f}  {text}")
    out = Path(__file__).parent / "docs" / "results.json"
    out.write_text(json.dumps({"model": MODEL, "cash": CASH, "examples": results}, indent=2) + "\n")


if __name__ == "__main__":
    main()
