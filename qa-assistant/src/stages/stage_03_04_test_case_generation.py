"""
stage_03_04_test_case_generation.py — Stages 3-4: generate structured test
cases from approved acceptance criteria, then gate on human review.

Book Part: Part VIII, Ch.68.
"""

import json
import os
from difflib import SequenceMatcher
from jsonschema import validate, ValidationError
from anthropic import Anthropic

import sys
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from schemas import TEST_CASE_SCHEMA

client = Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))

GENERATION_PROMPT_TEMPLATE = """You are generating test cases from approved acceptance criteria for a
Salesforce {cloud} feature. For EACH acceptance criterion:
1. Generate one positive-path test case.
2. Generate at least one negative-path test case if the criterion
   implies a validation rule, permission check, or required field.
3. Generate a boundary test case if the criterion involves a numeric
   limit, date range, or threshold.
Output a JSON array of test cases matching this schema exactly:
{schema}
Set priority to P0 if the criterion involves financial calculation,
PII/PHI exposure, or an irreversible action; otherwise P1 or P2.

ACCEPTANCE CRITERIA (JSON): {ac_json}
"""


def generate_test_cases(parsed_requirement: dict, cloud: str = "Sales Cloud") -> list[dict]:
    """Stage 3: generate one or more test cases per acceptance criterion."""
    prompt = GENERATION_PROMPT_TEMPLATE.format(
        cloud=cloud,
        schema=json.dumps(TEST_CASE_SCHEMA),
        ac_json=json.dumps(parsed_requirement["acceptanceCriteria"]),
    )

    response = client.messages.create(
        model="claude-sonnet-4-6", max_tokens=3000,
        messages=[{"role": "user", "content": prompt}],
    )
    raw_text = response.content[0].text.strip().removeprefix("```json").removesuffix("```").strip()
    test_cases = json.loads(raw_text)

    for tc in test_cases:
        tc["reviewStatus"] = "Pending"
        validate(instance=tc, schema=TEST_CASE_SCHEMA)

    return deduplicate(test_cases)


def deduplicate(test_cases: list[dict], similarity_threshold: float = 0.85) -> list[dict]:
    """Filters near-duplicate test cases by title similarity (Ch.68 Failure
    Modes: 'coverage inflation' from redundant near-duplicates)."""
    unique = []
    for tc in test_cases:
        if not any(
            SequenceMatcher(None, tc["title"], existing["title"]).ratio() > similarity_threshold
            for existing in unique
        ):
            unique.append(tc)
    return unique


def check_ac_coverage(parsed_requirement: dict, test_cases: list[dict]) -> list[str]:
    """Traceability check (Ch.68): every AC ID must map to at least one
    test case. Returns a list of uncovered AC IDs — should be empty."""
    covered_ac_ids = {tc["sourceAcId"] for tc in test_cases}
    all_ac_ids = {ac["id"] for ac in parsed_requirement["acceptanceCriteria"]}
    return sorted(all_ac_ids - covered_ac_ids)


def submit_for_review(test_cases: list[dict], review_queue) -> None:
    """Stage 4: post to the review queue (Slack, internal UI, or Jira
    comments — review_queue is an injected client so this stays testable
    independent of the actual notification channel)."""
    for tc in test_cases:
        review_queue.post_for_approval(tc)


def auto_approve_low_risk(test_cases: list[dict], auto_approve_below_priority: str | None) -> list[dict]:
    """Optional: auto-approve P2 cases once trust is established (Ch.68
    Design Trade-offs). Defaults to None (no auto-approval) — only enable
    after tracking the generator's edit/rejection rate on P2 cases."""
    if auto_approve_below_priority is None:
        return test_cases
    for tc in test_cases:
        if tc["priority"] == "P2" and auto_approve_below_priority == "P2":
            tc["reviewStatus"] = "Approved"
    return test_cases
