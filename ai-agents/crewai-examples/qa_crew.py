"""
qa_crew.py — a CrewAI example implementing a two-agent crew that mirrors
Handbook Part VIII, Ch.67–68: one agent parses a Jira-style requirement
into structured acceptance criteria, a second agent generates test cases
from those criteria.

Book Part: Part IV/V — agent framework survey; this is the CrewAI example
referenced alongside the AutoGen and OpenAI Agents SDK equivalents in this
same folder, so teams can compare framework ergonomics directly.

Install: pip install crewai crewai-tools
"""

from crewai import Agent, Task, Crew, Process
from crewai.llm import LLM

llm = LLM(model="claude-sonnet-4-6")

requirement_parser = Agent(
    role="Requirement Analyst",
    goal="Convert a raw user story into structured, unambiguous acceptance criteria",
    backstory=(
        "You are a meticulous business analyst who never invents requirements "
        "that aren't stated or clearly implied. When a story is ambiguous, you "
        "flag it instead of guessing — matching the ambiguity-gate pattern from "
        "Handbook Ch.67."
    ),
    llm=llm,
    verbose=True,
)

test_case_generator = Agent(
    role="QA Test Case Designer",
    goal="Generate structured, reviewable test cases from approved acceptance criteria",
    backstory=(
        "You are a senior QA engineer who always includes positive, negative, "
        "and boundary test cases for every acceptance criterion — not just the "
        "literal happy path — following the coverage-expansion approach from "
        "Handbook Ch.68."
    ),
    llm=llm,
    verbose=True,
)


def build_crew(story_title: str, story_description: str) -> Crew:
    parse_task = Task(
        description=(
            f"Parse this user story into structured acceptance criteria.\n\n"
            f"Title: {story_title}\nDescription: {story_description}\n\n"
            f"Output a numbered list of acceptance criteria in Given/When/Then form. "
            f"If anything is ambiguous or missing, list it under 'Ambiguities' instead "
            f"of guessing."
        ),
        expected_output="A numbered list of acceptance criteria, plus an Ambiguities section if applicable.",
        agent=requirement_parser,
    )

    generate_task = Task(
        description=(
            "Using the acceptance criteria from the previous task, generate test cases. "
            "For each acceptance criterion, produce at least one positive test case, "
            "one negative test case if a validation rule is implied, and one boundary "
            "test case if a numeric limit or threshold is implied. Assign priority "
            "(P0/P1/P2) based on whether the criterion involves financial calculation, "
            "PII/PHI exposure, or an irreversible action (P0), or general functionality "
            "(P1/P2)."
        ),
        expected_output="A structured list of test cases with: id, title, type, priority, steps, expected result.",
        agent=test_case_generator,
        context=[parse_task],
    )

    return Crew(
        agents=[requirement_parser, test_case_generator],
        tasks=[parse_task, generate_task],
        process=Process.sequential,
        verbose=True,
    )


if __name__ == "__main__":
    crew = build_crew(
        story_title="PROJ-4821: Closed Won validation",
        story_description=(
            "As a sales rep, closing an Opportunity as Closed Won must require "
            "an Amount and a Close Date, and must auto-create a Task to notify "
            "the Deal Desk."
        ),
    )
    result = crew.kickoff()
    print("\n--- Final Output ---\n")
    print(result)
