"""
test_prompts.py — regression suite for the versioned prompt templates in
prompts.yaml.

Book Part: Part II — "prompt regression suites": prompts change behavior
in ways plain unit tests don't catch, so this suite checks three things
for every prompt version:

  1. Schema conformance — output always validates against its declared schema.
  2. Known-case regression — a fixed set of inputs with expected properties
     (not exact-match, since LLM output varies) continue to hold.
  3. Ambiguity-gate behavior — a deliberately vague input is still flagged,
     not silently guessed (Handbook Ch.67).

Run: pytest test_prompts.py -v
Requires: ANTHROPIC_API_KEY environment variable
"""

import json
import os
import yaml
import pytest
from jsonschema import validate, ValidationError
from anthropic import Anthropic

client = Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

with open(os.path.join(os.path.dirname(__file__), "prompts.yaml")) as f:
    PROMPTS = yaml.safe_load(f)


def render_prompt(template: str, **kwargs) -> str:
    rendered = template
    for key, value in kwargs.items():
        rendered = rendered.replace("{{" + key + "}}", value)
    return rendered


def call_llm(prompt_text: str) -> dict:
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1000,
        messages=[{"role": "user", "content": prompt_text}],
    )
    raw_text = response.content[0].text
    cleaned = raw_text.strip().removeprefix("```json").removesuffix("```").strip()
    return json.loads(cleaned)


def load_schema(schema_ref: str) -> dict:
    path = os.path.join(os.path.dirname(__file__), schema_ref)
    with open(path) as f:
        return json.load(f)


class TestRequirementParserPrompt:
    """Regression suite for requirement_parser_v1."""

    prompt_config = PROMPTS["requirement_parser_v1"]
    schema = load_schema(prompt_config["schema_ref"])

    def test_clear_requirement_produces_valid_schema_and_high_confidence(self):
        prompt = render_prompt(
            self.prompt_config["template"],
            title="Closed Won validation",
            description="Closing an Opportunity as Closed Won must require an Amount and a Close Date.",
            acceptance_criteria_text=(
                "Given an Opportunity, When the user sets Stage to Closed Won without "
                "an Amount, Then the save is blocked with a validation error."
            ),
        )
        result = call_llm(prompt)

        validate(instance=result, schema=self.schema)  # raises ValidationError on schema mismatch
        assert result["confidence"] >= 0.6, "A clear, well-formed requirement should parse with high confidence"
        assert len(result["acceptanceCriteria"]) >= 1
        assert result["ambiguityFlags"] == [] or result["confidence"] >= 0.6

    def test_vague_requirement_triggers_ambiguity_gate(self):
        """This is the test that would catch a prompt regression toward
        over-confident guessing (Handbook Ch.67 Failure Modes)."""
        prompt = render_prompt(
            self.prompt_config["template"],
            title="Improve the thing",
            description="Make the opportunity flow better somehow.",
            acceptance_criteria_text="It should just work correctly.",
        )
        result = call_llm(prompt)

        validate(instance=result, schema=self.schema)
        assert result["confidence"] < 0.6, (
            "A deliberately vague requirement must be flagged with low confidence, "
            "not parsed as if it were clear — this is the ambiguity-gate regression check."
        )
        assert len(result["ambiguityFlags"]) >= 1

    def test_preserves_salesforce_field_names_exactly(self):
        prompt = render_prompt(
            self.prompt_config["template"],
            title="Field preservation check",
            description="Testing that exact API names survive parsing.",
            acceptance_criteria_text=(
                "Given an Opportunity, When Amount__c is null, Then block save on the "
                "CloseDate field validation."
            ),
        )
        result = call_llm(prompt)
        validate(instance=result, schema=self.schema)

        full_text = json.dumps(result)
        assert "Amount__c" in full_text, "Custom field API name must be preserved exactly, not paraphrased"
        assert "CloseDate" in full_text


class TestFailureClassificationPrompt:
    """Regression suite for failure_classification_v1 (text-only inputs; the
    real pipeline also sends an image — see ScreenshotAnalyzer.java for the
    multimodal call)."""

    prompt_config = PROMPTS["failure_classification_v1"]
    schema = load_schema(prompt_config["schema_ref"])

    def test_schema_conformance_on_a_typical_failure_description(self):
        prompt = self.prompt_config["template"] + (
            "\n\nFailing assertion: Amount field should show a required-field error.\n"
            "Actual: No error shown, record saved successfully.\n"
            "Console log: no errors logged.\nNetwork log: 200 OK on save."
        )
        result = call_llm(prompt)
        validate(instance=result, schema=self.schema)
        assert result["category"] in [
            "Real Defect", "Environment/Data Issue", "Flaky Locator",
            "Test Script Defect", "Ambiguous"
        ]

    @pytest.mark.parametrize("invalid_category", ["Not A Real Category", ""])
    def test_schema_rejects_invalid_category(self, invalid_category):
        with pytest.raises(ValidationError):
            validate(instance={
                "category": invalid_category, "confidence": 0.9, "rootCauseHypothesis": "test"
            }, schema=self.schema)
