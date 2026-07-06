"""
qa_agent.py — the same requirement-parsing -> test-case-generation flow,
implemented with the OpenAI Agents SDK's handoff pattern, for direct
framework comparison alongside crewai-examples/ and autogen-examples/.

The Agents SDK models this as explicit, typed handoffs between agents with
structured outputs — closer to the strict-schema approach the Handbook
recommends in Ch.67 ("constrain LLM output to a fixed JSON schema") than
CrewAI's free-text task outputs or AutoGen's conversational messages.

Install: pip install openai-agents
"""

import asyncio
from pydantic import BaseModel
from agents import Agent, Runner, handoff


class AcceptanceCriterion(BaseModel):
    id: str
    given: str
    when: str
    then: str


class ParsedRequirement(BaseModel):
    issue_key: str
    acceptance_criteria: list[AcceptanceCriterion]
    ambiguity_flags: list[str]
    confidence: float


class TestCase(BaseModel):
    test_case_id: str
    source_ac_id: str
    title: str
    type: str  # Functional | Negative | Boundary
    priority: str  # P0 | P1 | P2
    steps: list[str]
    expected_result: str


class TestCaseBatch(BaseModel):
    test_cases: list[TestCase]


test_case_generator = Agent(
    name="QATestDesigner",
    instructions=(
        "Generate test cases from the given structured acceptance criteria. "
        "For each criterion, produce at least one positive case, a negative "
        "case if a validation rule is implied, and a boundary case if a "
        "numeric limit or threshold is implied (Handbook Ch.68). Assign "
        "priority P0 to criteria involving financial calculations, PII/PHI "
        "exposure, or irreversible actions."
    ),
    output_type=TestCaseBatch,
)

requirement_parser = Agent(
    name="RequirementAnalyst",
    instructions=(
        "Parse the given user story into structured acceptance criteria in "
        "Given/When/Then form. Do not invent criteria not stated or clearly "
        "implied. If acceptance criteria are missing or contradictory, list "
        "each issue in ambiguity_flags and set confidence below 0.6 "
        "(Handbook Ch.67 ambiguity-gate pattern). If confidence is 0.6 or "
        "above, hand off to QATestDesigner to generate test cases."
    ),
    output_type=ParsedRequirement,
    handoffs=[handoff(test_case_generator)],
)


async def main():
    story = (
        "PROJ-4821: As a sales rep, closing an Opportunity as Closed Won must "
        "require an Amount and a Close Date, and must auto-create a Task to "
        "notify the Deal Desk."
    )

    result = await Runner.run(requirement_parser, input=story)
    print("Final output:")
    print(result.final_output)


if __name__ == "__main__":
    asyncio.run(main())
