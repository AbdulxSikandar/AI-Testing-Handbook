"""
stage_05_06_code_generation.py — Stages 5-6: generate Playwright Java test
code from an approved test case, then validate it (compile + static
analysis) before it's ever executed against a real environment.

Book Part: Part VIII, Ch.69.
"""

import json
import os
import subprocess
from anthropic import Anthropic

client = Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))

CODE_GEN_PROMPT_TEMPLATE = """You are generating a Playwright Java test method for the following
approved test case. Reuse existing Page Object methods wherever possible;
only add a new Page Object method if no existing one covers the needed
interaction. Do not use Thread.sleep(). Every test method must contain at
least one meaningful assertion — never generate a test with no assertions.

EXISTING PAGE OBJECTS (class name -> available methods):
{page_object_summary}

TEST CASE (JSON): {test_case_json}

Output ONLY the Java test method body (no markdown fences, no class wrapper).
"""


def generate_test_code(test_case: dict, page_object_summary: dict) -> str:
    """Stage 5: generate a Playwright Java test method for one test case."""
    prompt = CODE_GEN_PROMPT_TEMPLATE.format(
        page_object_summary=json.dumps(page_object_summary),
        test_case_json=json.dumps(test_case),
    )
    response = client.messages.create(
        model="claude-sonnet-4-6", max_tokens=1000,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.content[0].text.strip()


def wrap_in_test_class(method_body: str, class_name: str, package: str = "suites") -> str:
    return f"""package {package};

import org.testng.annotations.Test;
import pages.OpportunityPage;
import static org.testng.Assert.*;

public class {class_name} {{

{method_body}

}}
"""


def compile_and_validate(java_source: str, source_dir: str, max_retries: int = 3) -> dict:
    """
    Stage 6: compile-gate + static analysis, with a bounded self-correction
    loop (Ch.69 Design Trade-offs: cap retries; never loop indefinitely).
    Returns {"success": bool, "attempts": int, "error": str|None}.
    """
    attempt = 0
    current_source = java_source

    while attempt < max_retries:
        attempt += 1
        compile_result = _try_compile(current_source, source_dir)

        if compile_result["success"]:
            static_result = _run_static_analysis(current_source)
            if not static_result["passed"]:
                return {
                    "success": False, "attempts": attempt,
                    "error": f"Static analysis failed: {static_result['violations']}",
                    "requires_human_review": True,
                }
            return {"success": True, "attempts": attempt, "error": None}

        # Compile failed — regenerate with the compiler error fed back,
        # bounded by max_retries.
        current_source = _regenerate_with_error(current_source, compile_result["error"])

    return {
        "success": False, "attempts": attempt,
        "error": "Max compile retries exceeded",
        "requires_human_review": True,
    }


def _try_compile(java_source: str, source_dir: str) -> dict:
    file_path = os.path.join(source_dir, "GeneratedTest.java")
    with open(file_path, "w") as f:
        f.write(java_source)

    result = subprocess.run(
        ["javac", "-cp", os.environ.get("CLASSPATH", "."), file_path],
        capture_output=True, text=True,
    )
    return {"success": result.returncode == 0, "error": result.stderr}


def _run_static_analysis(java_source: str) -> dict:
    """Simplified static checks matching Ch.69's house rules. In production,
    delegate to Checkstyle/PMD with a custom rule set."""
    violations = []
    if "Thread.sleep" in java_source:
        violations.append("Hardcoded Thread.sleep() call — use Playwright's auto-waiting instead")
    if "assert" not in java_source.lower():
        violations.append("No assertion found — a test with no assertions always passes trivially")
    return {"passed": len(violations) == 0, "violations": violations}


def _regenerate_with_error(previous_source: str, compiler_error: str) -> str:
    prompt = f"""The following Playwright Java test failed to compile:

{previous_source}

Compiler error:
{compiler_error}

Fix the code and output ONLY the corrected Java source (no markdown fences)."""
    response = client.messages.create(
        model="claude-sonnet-4-6", max_tokens=1000,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.content[0].text.strip()
