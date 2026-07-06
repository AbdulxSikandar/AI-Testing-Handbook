"""
test_classification_eval.py — using DeepEval to benchmark the failure/case
classification model's accuracy against a labeled validation set.

Book Part: Part III — evaluation frameworks; implements the "classification
accuracy benchmark" AI prompt referenced in Handbook Part VII Ch.64 and
Part VIII Ch.72, but as an automated, CI-runnable eval instead of an
ad hoc agent prompt.

Install: pip install deepeval
"""

import json
import os
from deepeval import assert_test, evaluate
from deepeval.metrics import GEval
from deepeval.test_case import LLMTestCase, LLMTestCaseParams

# Labeled validation set: (input_case_text, expected_category).
# In production this would be loaded from the rolling 200-case validation
# set referenced in Handbook Ch.64's "Classification accuracy benchmark" prompt.
LABELED_CASES = [
    {
        "input": "My invoice shows a charge I don't recognize from last month, can you explain it?",
        "expected_category": "Billing",
    },
    {
        "input": "The app crashes every time I try to upload a photo larger than 5MB.",
        "expected_category": "Technical Issue",
    },
    {
        "input": "I'd like to cancel my subscription and get a refund for this month.",
        "expected_category": "Billing",
    },
    {
        "input": "Your website's checkout page won't load on Safari, only Chrome works.",
        "expected_category": "Technical Issue",
    },
    {
        "input": "Can I upgrade my plan to include more users?",
        "expected_category": "Account Management",
    },
]

classification_accuracy_metric = GEval(
    name="ClassificationAccuracy",
    criteria=(
        "Determine whether the 'actual output' category exactly matches the "
        "'expected output' category. This is a strict categorical match, not "
        "a semantic-similarity judgment."
    ),
    evaluation_params=[LLMTestCaseParams.ACTUAL_OUTPUT, LLMTestCaseParams.EXPECTED_OUTPUT],
    threshold=1.0,  # exact match required per test case
)


def classify_case(case_text: str) -> str:
    """
    Stand-in for the real classification call (Einstein Case Classification,
    or a custom LLM-based classifier). Replace with your actual model call.
    """
    from anthropic import Anthropic
    client = Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=20,
        messages=[{
            "role": "user",
            "content": (
                f"Classify this support case into exactly one category: "
                f"Billing, Technical Issue, or Account Management. "
                f"Reply with only the category name.\n\nCase: {case_text}"
            ),
        }],
    )
    return response.content[0].text.strip()


def build_test_cases() -> list[LLMTestCase]:
    test_cases = []
    for labeled in LABELED_CASES:
        predicted = classify_case(labeled["input"])
        test_cases.append(LLMTestCase(
            input=labeled["input"],
            actual_output=predicted,
            expected_output=labeled["expected_category"],
        ))
    return test_cases


def test_classification_accuracy_meets_threshold():
    """
    CI-runnable test: fails if overall accuracy on the labeled set drops
    below 80%, matching the threshold referenced in Handbook Ch.64's test
    suite (SVC-07).
    """
    test_cases = build_test_cases()
    correct = sum(1 for tc in test_cases if tc.actual_output == tc.expected_output)
    accuracy = correct / len(test_cases)

    print(f"Classification accuracy: {accuracy:.1%} ({correct}/{len(test_cases)})")
    assert accuracy >= 0.80, (
        f"Classification accuracy {accuracy:.1%} fell below the 80% threshold — "
        f"this is the drift-detection check described in Handbook Ch.72's "
        f"'Classification drift monitor' AI prompt, now automated as a CI gate."
    )


def test_per_case_classification_with_geval():
    """Runs DeepEval's GEval metric per test case for detailed reporting."""
    test_cases = build_test_cases()
    evaluate(test_cases, [classification_accuracy_metric])


if __name__ == "__main__":
    test_classification_accuracy_meets_threshold()
