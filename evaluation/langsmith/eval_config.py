"""
eval_config.py — LangSmith evaluation configuration for the requirement-
parsing stage (Handbook Ch.67), tracing every LLM call and scoring output
against a reference dataset.

Book Part: Part III — evaluation frameworks. Where deepeval/ focuses on
one-off accuracy assertions suited to a CI gate, LangSmith is used here for
ongoing tracing/observability — useful when you want to inspect *why* a
production parsing call produced a low-confidence result, not just whether
a benchmark passed.

Install: pip install langsmith
"""

import os
from langsmith import Client
from langsmith.evaluation import evaluate
from langsmith.schemas import Example, Run

client = Client(api_key=os.environ["LANGSMITH_API_KEY"])

DATASET_NAME = "requirement-parsing-eval-v1"


def ensure_dataset_exists():
    """
    Creates (or reuses) a LangSmith dataset of (jira_story -> expected
    acceptance criteria count + expected confidence band) reference examples.
    """
    existing = list(client.list_datasets(dataset_name=DATASET_NAME))
    if existing:
        return existing[0]

    dataset = client.create_dataset(dataset_name=DATASET_NAME, description=(
        "Reference examples for the requirement-parsing prompt (Ch.67), "
        "covering clear, vague, and edge-case Jira stories."
    ))

    examples = [
        {
            "inputs": {
                "title": "Closed Won validation",
                "description": "Closing an Opportunity as Closed Won must require an Amount and a Close Date.",
            },
            "outputs": {"expected_ac_count_min": 1, "expected_confidence_min": 0.6},
        },
        {
            "inputs": {
                "title": "Improve the thing",
                "description": "Make the opportunity flow better somehow.",
            },
            "outputs": {"expected_ac_count_min": 0, "expected_confidence_max": 0.6},
        },
    ]
    for ex in examples:
        client.create_example(
            inputs=ex["inputs"], outputs=ex["outputs"], dataset_id=dataset.id
        )
    return dataset


def requirement_parser_target(inputs: dict) -> dict:
    """The function under evaluation — wraps the actual parsing call."""
    from anthropic import Anthropic
    anthropic_client = Anthropic()

    prompt = (
        f"Parse this story into structured acceptance criteria as JSON with "
        f"fields acceptanceCriteria (array) and confidence (0-1). If unclear, "
        f"keep confidence below 0.6.\n\nTitle: {inputs['title']}\n"
        f"Description: {inputs['description']}"
    )
    response = anthropic_client.messages.create(
        model="claude-sonnet-4-6", max_tokens=500,
        messages=[{"role": "user", "content": prompt}],
    )
    import json
    text = response.content[0].text.strip().removeprefix("```json").removesuffix("```").strip()
    return json.loads(text)


def confidence_band_correct(run: Run, example: Example) -> dict:
    """Custom LangSmith evaluator: checks output confidence falls in the expected band."""
    actual_confidence = run.outputs.get("confidence", 0)
    expected = example.outputs

    if "expected_confidence_min" in expected:
        passed = actual_confidence >= expected["expected_confidence_min"]
    elif "expected_confidence_max" in expected:
        passed = actual_confidence <= expected["expected_confidence_max"]
    else:
        passed = True

    return {"key": "confidence_band_correct", "score": 1 if passed else 0}


def ac_count_correct(run: Run, example: Example) -> dict:
    """Custom evaluator: checks acceptance-criteria count meets the minimum expected."""
    actual_count = len(run.outputs.get("acceptanceCriteria", []))
    expected_min = example.outputs.get("expected_ac_count_min", 0)
    return {"key": "ac_count_correct", "score": 1 if actual_count >= expected_min else 0}


def run_evaluation():
    dataset = ensure_dataset_exists()
    results = evaluate(
        requirement_parser_target,
        data=dataset.name,
        evaluators=[confidence_band_correct, ac_count_correct],
        experiment_prefix="requirement-parser-v1",
    )
    print(results)


if __name__ == "__main__":
    run_evaluation()
