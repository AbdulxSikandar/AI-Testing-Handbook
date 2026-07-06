"""
stage_01_02_requirement_ingestion.py — Stages 1-2 of the pipeline: Jira
trigger/ingestion and LLM-based requirement parsing.

Book Part: Part VIII, Ch.67.
"""

import json
import os
from jsonschema import validate, ValidationError
from anthropic import Anthropic

import sys
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from schemas import PARSED_REQUIREMENT_SCHEMA

client = Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))

PARSING_PROMPT_TEMPLATE = """You are extracting structured test requirements from a Jira story.
Given the story title, description, and acceptance criteria text below,
output ONLY valid JSON matching the schema provided. Rules:
- Do not invent acceptance criteria not present or clearly implied.
- If acceptance criteria are missing, contradictory, or too vague to
  test unambiguously, list each issue in ambiguityFlags and set
  confidence below 0.6.
- Preserve any Salesforce object/field names exactly as written.

STORY TITLE: {title}
DESCRIPTION: {description}
ACCEPTANCE CRITERIA: {acceptance_criteria_text}
"""


def fetch_jira_issue(issue_key: str, jira_client) -> dict:
    """Stage 1: fetch the full issue via the Jira REST API (see mcp-server/
    for an MCP-based alternative to a direct REST client)."""
    issue = jira_client.issue(issue_key)
    return {
        "issueKey": issue_key,
        "title": issue.fields.summary,
        "description": adf_to_text(issue.fields.description),
        "acceptance_criteria_text": extract_acceptance_criteria_field(issue),
    }


def adf_to_text(adf_doc: dict) -> str:
    """Converts Atlassian Document Format to plain text. Recursively walks
    the node tree, concatenating 'text' nodes (Ch.67 Failure Modes: tables
    and images can be dropped here — extend this for your org's content)."""
    if not adf_doc:
        return ""
    parts = []

    def walk(node):
        if isinstance(node, dict):
            if node.get("type") == "text":
                parts.append(node.get("text", ""))
            for child in node.get("content", []):
                walk(child)
            if node.get("type") in ("paragraph", "heading"):
                parts.append("\n")
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(adf_doc)
    return "".join(parts).strip()


def extract_acceptance_criteria_field(issue) -> str:
    """Resolve the 'Acceptance Criteria' custom field by name, not a
    hardcoded field ID (Ch.67 Failure Modes: custom field IDs drift)."""
    for field_id, value in issue.raw["fields"].items():
        field_meta = issue.raw.get("names", {}).get(field_id, "")
        if "acceptance criteria" in field_meta.lower() and value:
            return value if isinstance(value, str) else adf_to_text(value)
    return ""


def parse_requirement(raw_issue: dict) -> dict:
    """Stage 2: LLM-based parsing into the strict PARSED_REQUIREMENT_SCHEMA."""
    prompt = PARSING_PROMPT_TEMPLATE.format(**{
        k: raw_issue[k] for k in ("title", "description", "acceptance_criteria_text")
    })

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1500,
        messages=[{"role": "user", "content": prompt}],
    )
    raw_text = response.content[0].text.strip()
    cleaned = raw_text.removeprefix("```json").removesuffix("```").strip()

    parsed = json.loads(cleaned)
    parsed["issueKey"] = raw_issue["issueKey"]

    try:
        validate(instance=parsed, schema=PARSED_REQUIREMENT_SCHEMA)
    except ValidationError as e:
        raise ValueError(f"Requirement parsing output failed schema validation: {e.message}")

    return parsed


def route_if_ambiguous(parsed: dict, confidence_threshold: float, jira_client) -> bool:
    """Ambiguity gate (Ch.67): returns True if the story was flagged back
    to the reporter and the pipeline should stop here for this story."""
    if parsed["confidence"] < confidence_threshold or parsed["ambiguityFlags"]:
        comment_body = (
            "🤖 Automated QA pipeline: this story's acceptance criteria could not "
            "be parsed with sufficient confidence to generate tests automatically.\n\n"
            f"Confidence: {parsed['confidence']:.2f}\n"
            f"Issues found:\n" + "\n".join(f"- {flag}" for flag in parsed["ambiguityFlags"])
        )
        jira_client.add_comment(parsed["issueKey"], comment_body)
        return True
    return False
