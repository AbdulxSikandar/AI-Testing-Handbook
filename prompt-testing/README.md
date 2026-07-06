# prompt-testing

**Book Part:** Part II — prompt regression suites.

Prompts are versioned, testable artifacts here, not inline strings buried
in application code. This mirrors the guidance in Handbook Ch.84: "version
prompts and schemas separately from code so changes can be reviewed, tested,
and rolled back independently of code deploys."

## What's here

| File | Purpose |
|---|---|
| `prompts.yaml` | Versioned prompt templates (currently `requirement_parser_v1`, `failure_classification_v1`) |
| `schemas/` | JSON Schemas each prompt's output must validate against |
| `test_prompts.py` | pytest suite checking schema conformance, known-case regressions, and ambiguity-gate behavior |

## Why this matters

A prompt can be edited (to fix one issue) and silently break something else
— e.g., making the ambiguity gate over-confident again. This suite exists
specifically to catch that class of regression, which ordinary code review
of the prompt text alone won't reliably catch.

## Running the suite

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-...
pytest test_prompts.py -v
```

## Adding a new prompt version

1. Add a new entry to `prompts.yaml` (e.g., `requirement_parser_v2`) —
   don't overwrite `v1` in place, so any pipeline still pinned to v1 keeps
   working during rollout.
2. Add or update the referenced schema in `schemas/` if the output shape changed.
3. Add a test class for the new version, reusing the ambiguity-gate and
   schema-conformance test pattern from `TestRequirementParserPrompt`.
4. Only cut over the pipeline's live prompt reference (in `qa-assistant/`)
   once the new version's suite passes consistently across multiple runs —
   LLM output has some run-to-run variance, so a single green run isn't
   sufficient confidence for a prompt change.
