# qa-assistant

**Book Part:** Part VIII — Build a Complete AI QA Assistant (the capstone).

The end-to-end 12-stage pipeline from Ch.66, implemented stage-by-stage.
Each module in `src/stages/` corresponds to the chapter that documents it —
see the table below. This is a **reference implementation**, not a
drop-in production system: endpoint names, schemas, and thresholds are
illustrative and should be adapted to your Jira instance, Salesforce org,
and CI platform (see Handbook Part VIII's "A note on scope").

## Stage to Chapter to File Map

| Stages | Chapter | File |
|---|---|---|
| 1-2: Jira ingestion, requirement parsing | Ch.67 | `src/stages/stage_01_02_requirement_ingestion.py` |
| 3-4: Test case generation, review gate | Ch.68 | `src/stages/stage_03_04_test_case_generation.py` |
| 5-6: Code generation, validation | Ch.69 | `src/stages/stage_05_06_code_generation.py` |
| 7-8: Execution orchestration | Ch.70 | `src/stages/stage_07_08_execution_orchestration.py` |
| 9: Data validation | Ch.71 | `src/stages/stage_09_data_validation.py` |
| 10: Failure analysis | Ch.72 | `src/stages/stage_10_failure_analysis.py` |
| 11: Defect filing | Ch.73 | `src/stages/stage_11_defect_filing.py` |
| 12: Reporting | Ch.74 | `src/stages/stage_12_reporting.py` |

`src/schemas.py` holds the strict JSON schemas passed between stages.
`src/orchestrator.py` wires all of the above together into one pipeline run.
`config/pipeline.yaml` holds every tunable referenced across Ch.66-74
(confidence thresholds, retry counts, filing caps, etc.) in one place.

## Setup

```bash
cd qa-assistant
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

Required environment variables:

```bash
export ANTHROPIC_API_KEY=sk-...
export JIRA_BASE_URL=https://yourorg.atlassian.net
# Plus your Jira/Salesforce/CI credentials, injected via the `clients` dict
# in orchestrator.py -- see that file's docstring for the expected shape.
```

## Running the reference walkthrough

The orchestrator's dry-run mode reproduces the PROJ-4821 example from
Handbook Part VIII, Appendix B, through Stage 6 (it stops before touching
a real CI/Salesforce environment):

```bash
python -m src.orchestrator --issue-key PROJ-4821 --dry-run
```

Remove `--dry-run` only once you've supplied real, working clients for
Jira, Salesforce, your CI provider, and a review queue -- running the full
pipeline against placeholder clients will fail intentionally, since
`clients={}` in the `__main__` block is a stand-in, not a working config.

## Design principle: stages are independently testable

Each `stage_*.py` module can be unit-tested in isolation (mocking its
specific external dependency -- the Anthropic client, `sf_client`,
`jira_client`, etc.) without spinning up the full pipeline. This is the
same stage-isolation principle from Ch.66 that made the book's own
Failure Modes analysis possible chapter-by-chapter -- keep it that way as
you extend this reference implementation.

## Extending this pipeline

- To add a new pipeline stage (e.g., a Slack notification stage before
  Stage 12's email), create a new `stage_NN_description.py` module, add it
  to `orchestrator.py`'s import list and call sequence, and document its
  config in `pipeline.yaml` -- don't inline new logic directly into
  `orchestrator.py`.
- To swap an implementation detail (e.g., Jira to a different issue
  tracker), only the specific stage modules that call `jira_client` need
  to change; the schemas and stage boundaries stay the same.
