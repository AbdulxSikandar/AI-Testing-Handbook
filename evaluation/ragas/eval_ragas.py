"""
eval_ragas.py — using RAGAS to evaluate the faithfulness and relevance of an
Agentforce agent's responses when grounded in Knowledge articles.

Book Part: Part III — evaluation frameworks; Part X Ch.86 — Agentforce/
platform AI testing. RAGAS is purpose-built for RAG (retrieval-augmented
generation) evaluation, which fits an Agentforce agent grounded in
Knowledge/Data Cloud content better than a general classification metric —
the questions here are "did the agent stick to the source material" and
"was the retrieved context actually relevant," not simple accuracy.

Install: pip install ragas datasets
"""

import os
from datasets import Dataset
from ragas import evaluate
from ragas.metrics import faithfulness, answer_relevancy, context_precision, context_recall

os.environ.setdefault("OPENAI_API_KEY", os.environ.get("OPENAI_API_KEY", ""))
# RAGAS's default metrics use an OpenAI-compatible judge model; configure
# your judge model per RAGAS's LLM wrapper docs if using a different provider.


# Each row: the customer question, the agent's actual answer, the Knowledge
# article content retrieved as grounding, and (for context_recall) the
# ground-truth answer a human reviewer confirmed as correct.
EVAL_ROWS = [
    {
        "question": "What's your policy on returning a product after 30 days?",
        "answer": (
            "Our standard return window is 30 days from delivery. Items returned "
            "after 30 days may be eligible for store credit at our discretion, but "
            "not a full refund."
        ),
        "contexts": [
            "Return Policy: Items may be returned within 30 days of delivery for a "
            "full refund. Returns after 30 days but within 60 days may be offered "
            "store credit at the discretion of customer support."
        ],
        "ground_truth": (
            "Items can be returned within 30 days for a full refund; between 30 "
            "and 60 days, store credit may be offered at support's discretion."
        ),
    },
    {
        "question": "Do you ship internationally?",
        "answer": "Yes, we ship to over 40 countries with rates calculated at checkout.",
        "contexts": [
            "Shipping: We currently ship to 42 countries. International shipping "
            "rates are calculated at checkout based on destination and package weight."
        ],
        "ground_truth": "Yes, to 42 countries, with rates calculated at checkout.",
    },
]


def build_dataset() -> Dataset:
    return Dataset.from_dict({
        "question": [row["question"] for row in EVAL_ROWS],
        "answer": [row["answer"] for row in EVAL_ROWS],
        "contexts": [row["contexts"] for row in EVAL_ROWS],
        "ground_truth": [row["ground_truth"] for row in EVAL_ROWS],
    })


def run_evaluation():
    dataset = build_dataset()
    result = evaluate(
        dataset,
        metrics=[faithfulness, answer_relevancy, context_precision, context_recall],
    )
    print(result)

    # Faithfulness specifically catches hallucination: a low score here means
    # the agent's answer isn't well-supported by the retrieved Knowledge
    # article content (Handbook Ch.86 hallucination-testing guidance).
    df = result.to_pandas()
    low_faithfulness = df[df["faithfulness"] < 0.8]
    if not low_faithfulness.empty:
        print("\n⚠ Rows with low faithfulness (possible hallucination):")
        print(low_faithfulness[["question", "answer", "faithfulness"]])

    return result


if __name__ == "__main__":
    run_evaluation()
