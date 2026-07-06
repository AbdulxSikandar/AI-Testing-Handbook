"""
stage_10_failure_analysis.py — Stage 10: evidence bundling and AI-based
failure classification.

Book Part: Part VIII, Ch.72.

Note: the actual screenshot capture happens in the Playwright layer (see
playwright-java-framework/src/main/java/ai/ScreenshotAnalyzer.java for the
Java implementation this Python stage's classification logic mirrors).
This module handles bundling and confidence-gated routing once evidence
already exists.
"""

import json
import os
from anthropic import Anthropic

import sys
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from schemas import FAILURE_CLASSIFICATION_SCHEMA
from jsonschema import validate

client = Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))

CLASSIFICATION_PROMPT = """You are triaging a failed automated test. You are given:
- The failing assertion and its expected vs. actual value
- A screenshot at the point of failure
- The SOQL post-condition validation results
- The browser console/network log excerpt

Classify this failure into exactly one category:
Real Defect | Environment/Data Issue | Flaky Locator |
Test Script Defect | Ambiguous

Provide: category, confidence (0-1), and a one-paragraph
root-cause hypothesis referencing specific evidence.
Only 'Real Defect' should proceed to automatic defect filing.

Failing assertion: {failing_assertion}
SOQL validation results: {soql_results}
Console log: {console_log}
Network log: {network_log}
"""


def build_evidence_bundle(test_case_id: str, failing_assertion: str,
                           screenshot_path: str, soql_results: list[dict],
                           console_log: str, network_log: str) -> dict:
    return {
        "testCaseId": test_case_id,
        "failingAssertion": failing_assertion,
        "screenshotPath": screenshot_path,
        "soqlResults": soql_results,
        "consoleLog": console_log,
        "networkLog": network_log,
    }


def classify_failure(evidence_bundle: dict, image_base64: str) -> dict:
    """Sends the bundle to a vision-capable model and returns a validated
    classification dict matching FAILURE_CLASSIFICATION_SCHEMA."""
    prompt_text = CLASSIFICATION_PROMPT.format(
        failing_assertion=evidence_bundle["failingAssertion"],
        soql_results=json.dumps(evidence_bundle["soqlResults"]),
        console_log=evidence_bundle["consoleLog"] or "(not captured)",
        network_log=evidence_bundle["networkLog"] or "(not captured)",
    )

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=500,
        messages=[{
            "role": "user",
            "content": [
                {"type": "text", "text": prompt_text},
                {"type": "image", "source": {
                    "type": "base64", "media_type": "image/png", "data": image_base64}},
            ],
        }],
    )
    raw_text = response.content[0].text.strip().removeprefix("```json").removesuffix("```").strip()
    classification = json.loads(raw_text)
    validate(instance=classification, schema=FAILURE_CLASSIFICATION_SCHEMA)
    return classification


def route_classification(classification: dict, auto_file_confidence_threshold: float) -> str:
    """
    Confidence-gated routing (Ch.72): only high-confidence 'Real Defect'
    classifications proceed to Stage 11 (defect filing). Everything else
    is logged or routed to human triage.
    """
    if classification["category"] == "Real Defect" and classification["confidence"] >= auto_file_confidence_threshold:
        return "file_defect"
    if classification["confidence"] < auto_file_confidence_threshold:
        return "human_triage"
    return "log_only"  # e.g., high-confidence Flaky Locator or Environment/Data Issue
