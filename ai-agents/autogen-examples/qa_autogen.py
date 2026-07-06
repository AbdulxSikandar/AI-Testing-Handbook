"""
qa_autogen.py — the same requirement-parsing → test-case-generation flow as
qa_crew.py, implemented with AutoGen's conversational multi-agent pattern,
for direct framework comparison (Handbook Part IV/V agent framework survey).

Where CrewAI models this as sequential Tasks, AutoGen models it as a
conversation between agents with a group chat manager — useful when you
want the requirement analyst and test designer to go back and forth
(e.g., the designer asking a clarifying question) rather than a strict
one-way handoff.

Install: pip install pyautogen
"""

import os
import autogen

llm_config = {
    "config_list": [{
        "model": "claude-sonnet-4-6",
        "api_key": os.environ["ANTHROPIC_API_KEY"],
        "api_type": "anthropic",
    }],
    "temperature": 0.2,
}

requirement_analyst = autogen.AssistantAgent(
    name="RequirementAnalyst",
    system_message=(
        "You convert raw user stories into structured acceptance criteria in "
        "Given/When/Then form. Never invent criteria not stated or clearly "
        "implied. If the QATestDesigner asks a clarifying question you can't "
        "answer from the story text, say so explicitly rather than guessing "
        "(Handbook Ch.67 ambiguity-gate pattern)."
    ),
    llm_config=llm_config,
)

qa_test_designer = autogen.AssistantAgent(
    name="QATestDesigner",
    system_message=(
        "You generate test cases from acceptance criteria provided by the "
        "RequirementAnalyst. For each criterion, produce a positive case, a "
        "negative case if a validation rule is implied, and a boundary case "
        "if a numeric limit is implied (Handbook Ch.68). If a criterion is "
        "unclear, ask RequirementAnalyst a clarifying question before "
        "generating a test case for it. When you have complete test cases "
        "for every criterion, reply with TERMINATE."
    ),
    llm_config=llm_config,
)

user_proxy = autogen.UserProxyAgent(
    name="Pipeline",
    human_input_mode="NEVER",
    max_consecutive_auto_reply=6,
    is_termination_msg=lambda msg: "TERMINATE" in msg.get("content", ""),
    code_execution_config=False,
)


def run_example():
    story = (
        "PROJ-4821: As a sales rep, closing an Opportunity as Closed Won must "
        "require an Amount and a Close Date, and must auto-create a Task to "
        "notify the Deal Desk."
    )

    group_chat = autogen.GroupChat(
        agents=[user_proxy, requirement_analyst, qa_test_designer],
        messages=[],
        max_round=10,
    )
    manager = autogen.GroupChatManager(groupchat=group_chat, llm_config=llm_config)

    user_proxy.initiate_chat(
        manager,
        message=f"Here is a user story to turn into test cases:\n\n{story}",
    )


if __name__ == "__main__":
    run_example()
