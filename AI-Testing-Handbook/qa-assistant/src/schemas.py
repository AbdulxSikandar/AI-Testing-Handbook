"""
schemas.py — the strict JSON schemas passed between pipeline stages.

Book Part: Part VIII, Ch.67 ("constrain LLM output to a fixed JSON schema
— never free text — so downstream stages can rely on structure").

Every stage module in this package imports its input/output schema from
here rather than defining inline dicts, so schema changes are made in
exactly one place.
"""

PARSED_REQUIREMENT_SCHEMA = {
    "type": "object",
    "required": ["issueKey", "title", "preconditions", "acceptanceCriteria", "ambiguityFlags", "confidence"],
    "additionalProperties": False,
    "properties": {
        "issueKey": {"type": "string"},
        "title": {"type": "string"},
        "preconditions": {"type": "array", "items": {"type": "string"}},
        "acceptanceCriteria": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["id", "given", "when", "then"],
                "additionalProperties": False,
                "properties": {
                    "id": {"type": "string"},
                    "given": {"type": "string"},
                    "when": {"type": "string"},
                    "then": {"type": "string"},
                },
            },
        },
        "ambiguityFlags": {"type": "array", "items": {"type": "string"}},
        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
    },
}

TEST_CASE_SCHEMA = {
    "type": "object",
    "required": ["testCaseId", "sourceAcId", "title", "type", "priority",
                 "preconditions", "steps", "expectedResult", "reviewStatus"],
    "additionalProperties": False,
    "properties": {
        "testCaseId": {"type": "string"},
        "sourceAcId": {"type": "string"},
        "title": {"type": "string"},
        "type": {"type": "string", "enum": ["Functional", "Negative", "Boundary", "Security"]},
        "priority": {"type": "string", "enum": ["P0", "P1", "P2"]},
        "preconditions": {"type": "array", "items": {"type": "string"}},
        "steps": {"type": "array", "items": {"type": "string"}},
        "expectedResult": {"type": "string"},
        "reviewStatus": {"type": "string", "enum": ["Pending", "Approved", "Edited", "Rejected"]},
    },
}

FAILURE_CLASSIFICATION_SCHEMA = {
    "type": "object",
    "required": ["category", "confidence", "rootCauseHypothesis"],
    "additionalProperties": False,
    "properties": {
        "category": {
            "type": "string",
            "enum": ["Real Defect", "Environment/Data Issue", "Flaky Locator",
                     "Test Script Defect", "Ambiguous"],
        },
        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
        "rootCauseHypothesis": {"type": "string"},
    },
}
