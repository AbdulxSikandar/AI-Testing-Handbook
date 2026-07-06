# evaluation

**Book Part:** Part III — evaluation frameworks for AI-driven testing.

Three evaluation frameworks, each suited to a different question:

| Framework | Folder | Best For | Used to Evaluate |
|---|---|---|---|
| DeepEval | `deepeval/` | CI-gate style pass/fail accuracy assertions | The Ch.64/72 case/failure classification model |
| LangSmith | `langsmith/` | Ongoing tracing + custom evaluators against a reference dataset | The Ch.67 requirement-parsing stage |
| RAGAS | `ragas/` | Faithfulness/hallucination and retrieval-quality scoring for RAG-grounded responses | An Agentforce agent grounded in Knowledge articles (Ch.86) |

## Why three different tools instead of one

They answer different questions:

- **"Is this classifier accurate enough to trust?"** → DeepEval, run as a
  CI gate that fails the build below a threshold (mirrors Handbook Ch.72's
  drift-monitor prompt, but automated).
- **"Why did this specific production call produce a low-confidence
  result?"** → LangSmith's tracing makes individual runs inspectable, which
  a pass/fail CI gate alone doesn't give you.
- **"Is the agent hallucinating, or is it faithfully grounded in the
  Knowledge article it retrieved?"** → RAGAS's `faithfulness` metric is
  purpose-built for exactly this RAG-specific failure mode, which neither
  DeepEval nor LangSmith's generic evaluators directly measure.

## Running the examples

```bash
pip install -r requirements.txt   # or just the framework you're testing

export ANTHROPIC_API_KEY=sk-...
python deepeval/test_classification_eval.py

export LANGSMITH_API_KEY=ls-...
python langsmith/eval_config.py

export OPENAI_API_KEY=sk-...   # RAGAS's default judge model
python ragas/eval_ragas.py
```

## Wiring into the qa-assistant pipeline

The DeepEval-style accuracy gate is the pattern used by
`qa-assistant/src/stages/stage_10_failure_analysis.py`'s classification
drift check — see that stage for how a CI-runnable eval like this gets
invoked automatically as part of the pipeline's own health monitoring
(Handbook Ch.72 "Design Trade-offs": revisit the confidence threshold
against measured accuracy, not a one-time guess).
