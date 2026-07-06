"""
orchestrator.py — wires all 12 stages together into one pipeline run.

Book Part: Part VIII, Ch.66. This is deliberately a thin coordination
layer: each stage's real logic lives in src/stages/, so the orchestrator
itself stays easy to read end-to-end (matching the stage-isolation
principle — a bug in one stage shouldn't require reading every other
stage to debug).

This mirrors the PROJ-4821 walkthrough in Handbook Part VIII, Appendix B.
Run with: python -m qa_assistant.src.orchestrator --issue-key PROJ-4821
(requires all environment variables documented in README.md)
"""

import argparse
import logging

from stages import (
    stage_01_02_requirement_ingestion as ingestion,
    stage_03_04_test_case_generation as test_gen,
    stage_05_06_code_generation as code_gen,
    stage_07_08_execution_orchestration as execution,
    stage_11_defect_filing as defect_filing,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("qa-assistant")


def run_pipeline(issue_key: str, config: dict, clients: dict, dry_run: bool = True) -> dict:
    """
    clients: a dict of injected dependencies (jira_client, sf_client,
    ci_client, review_queue, email_client) — kept as plain injected objects
    rather than a framework-specific DI container, so this stays easy to
    port to any Python environment.
    """
    log.info("=== Stage 1-2: Requirement ingestion & parsing ===")
    raw_issue = ingestion.fetch_jira_issue(issue_key, clients["jira_client"])
    parsed = ingestion.parse_requirement(raw_issue)

    if ingestion.route_if_ambiguous(
            parsed, config["llm"]["requirement_parsing_confidence_threshold"], clients["jira_client"]):
        log.warning("Story flagged as ambiguous — pipeline stopped, awaiting clarification.")
        return {"status": "stopped_ambiguous", "issueKey": issue_key}

    log.info("=== Stage 3-4: Test case generation & review gate ===")
    test_cases = test_gen.generate_test_cases(parsed)
    uncovered = test_gen.check_ac_coverage(parsed, test_cases)
    if uncovered:
        log.warning(f"Uncovered acceptance criteria: {uncovered}")
    test_cases = test_gen.auto_approve_low_risk(
        test_cases, config["test_generation"]["auto_approve_below_priority"])
    test_gen.submit_for_review(test_cases, clients["review_queue"])

    approved_cases = [tc for tc in test_cases if tc["reviewStatus"] == "Approved"]
    if not approved_cases:
        log.info("No test cases approved yet — pipeline paused pending review.")
        return {"status": "awaiting_review", "issueKey": issue_key, "testCases": test_cases}

    log.info("=== Stage 5-6: Code generation & validation ===")
    generated_classes = {}
    for tc in approved_cases:
        method_body = code_gen.generate_test_code(tc, page_object_summary={})
        source = code_gen.wrap_in_test_class(method_body, class_name=f"{tc['testCaseId']}Test")
        validation = code_gen.compile_and_validate(
            source, source_dir="/tmp/generated",
            max_retries=config["code_generation"]["max_compile_retries"])
        if validation["success"]:
            generated_classes[tc["testCaseId"]] = source
        else:
            log.error(f"Code generation failed for {tc['testCaseId']}: {validation['error']}")

    if dry_run:
        log.info("Dry run — stopping before execution/filing/reporting stages.")
        return {"status": "dry_run_complete", "issueKey": issue_key,
                "testCases": approved_cases, "generatedClasses": list(generated_classes.keys())}

    log.info("=== Stage 7-8: Execution orchestration ===")
    freshness = execution.check_sandbox_freshness(
        clients["sandbox_last_refresh_date"], config["execution"]["sandbox_freshness_max_days"])
    if not freshness["fresh"]:
        log.error(f"Sandbox stale ({freshness['days_since_refresh']} days) — blocking run.")
        return {"status": "blocked_stale_sandbox", "issueKey": issue_key}

    # Execution, evidence capture, and classification are largely handled by
    # the Playwright layer in production (see playwright-java-framework/) —
    # this orchestrator shows the coordination points, not a full JVM bridge.
    log.info("(Execution delegated to CI — see ci-cd/ for pipeline configs)")

    log.info("=== Stage 11: Defect filing ===")
    filer = defect_filing.DefectFiler(
        clients["jira_defect_client"],
        config["defect_filing"]["jira_project_key"],
        config["defect_filing"]["max_defects_per_run"],
    )
    # filer.file_or_update_defect(...) called per confirmed Real Defect
    # classification from Stage 10 — omitted here for brevity; see
    # stage_11_defect_filing.py's docstring for the expected input shape.

    log.info("=== Stage 12: Reporting ===")
    # reporting.build_html_report(...) / build_stakeholder_email(...) called
    # with the aggregated run_summary once Stages 7-11 have real results.

    return {"status": "complete", "issueKey": issue_key}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--issue-key", required=True)
    parser.add_argument("--dry-run", action="store_true", default=True)
    args = parser.parse_args()

    import yaml
    with open("config/pipeline.yaml") as f:
        pipeline_config = yaml.safe_load(f)

    log.info(f"Starting pipeline for {args.issue_key} (dry_run={args.dry_run})")
    # In production, construct real clients here (jira, salesforce, CI, etc.)
    # and pass them in place of the placeholder `clients` dict below.
    result = run_pipeline(args.issue_key, config=pipeline_config, clients={}, dry_run=args.dry_run)
    log.info(f"Pipeline result: {result}")
