# ai-agents

**Book Part:** Part IV/V — agent framework survey.

All three examples in this folder implement the **exact same task** —
parsing PROJ-4821 (the running example from Handbook Part VIII, Appendix B)
into acceptance criteria, then generating test cases from them — using a
different agent framework each time. Compare them directly to see how each
framework's design philosophy shows up in code.

| Framework | Folder | Orchestration Model | Output Structure |
|---|---|---|---|
| CrewAI | `crewai-examples/` | Sequential `Task` handoff between role-based `Agent`s | Free-text, guided by `expected_output` |
| AutoGen | `autogen-examples/` | Conversational multi-agent group chat | Free-text conversation, terminated by keyword |
| OpenAI Agents SDK | `openai-agents-sdk-examples/` | Typed `handoff()` between agents | Strict Pydantic schema (`ParsedRequirement`, `TestCaseBatch`) |

## Which one should I use?

- **Strict schema requirements** (feeding a downstream pipeline stage, as in
  `qa-assistant/`) → OpenAI Agents SDK's typed outputs need the least
  additional validation glue.
- **Back-and-forth clarification** between agents (e.g., the test designer
  asking the requirement analyst a follow-up question) → AutoGen's
  conversational model handles this naturally.
- **Role-based task pipelines** that read close to a project plan → CrewAI's
  `Agent`/`Task`/`Crew` vocabulary maps well to a QA team's existing mental
  model of "who does what."

None of these is "correct" — the Handbook's own `qa-assistant/` capstone
uses plain Python with explicit JSON-schema validation rather than any of
these frameworks, prioritizing minimal dependencies or full control over
every stage. Use this folder to evaluate whether a framework's ergonomics
are worth the added dependency for your team.

## Running an example

```bash
pip install -r requirements.txt   # or just the framework you're testing
export ANTHROPIC_API_KEY=sk-...
python crewai-examples/qa_crew.py
# or: python autogen-examples/qa_autogen.py
# or: python openai-agents-sdk-examples/qa_agent.py
```
