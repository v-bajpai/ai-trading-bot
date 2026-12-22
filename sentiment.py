"""Read headlines with FinBERT, a language model trained on financial news."""

from functools import lru_cache

MODEL = "ProsusAI/finbert"


@lru_cache(maxsize=1)
def _load():
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    return (
        AutoTokenizer.from_pretrained(MODEL),
        AutoModelForSequenceClassification.from_pretrained(MODEL).eval(),
    )


def score_headlines(headlines):
    """Score each headline from -1 (bad news) to 1 (good news).

    The score is the chance FinBERT gives to "positive" minus "negative", so
    neutral headlines land near 0.
    """
    if not headlines:
        return []
    import torch

    tokenizer, model = _load()
    tokens = tokenizer(
        list(headlines), return_tensors="pt", padding=True, truncation=True
    )
    with torch.no_grad():
        chances = torch.softmax(model(**tokens).logits, dim=-1)
    label = model.config.label2id
    return (chances[:, label["positive"]] - chances[:, label["negative"]]).tolist()
