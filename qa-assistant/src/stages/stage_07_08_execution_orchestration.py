"""
stage_07_08_execution_orchestration.py — Stages 7-8: queue validated test
classes as a CI job, verify environment freshness, and interpret results
under a fixed one-retry policy.

Book Part: Part VIII, Ch.70.
"""

import datetime


def check_sandbox_freshness(last_refresh_date: datetime.date, max_days: int = 7) -> dict:
    """Blocks the run if the sandbox is stale (Ch.70 Failure Modes:
    'stale-sandbox false failures')."""
    days_since_refresh = (datetime.date.today() - last_refresh_date).days
    return {
        "fresh": days_since_refresh <= max_days,
        "days_since_refresh": days_since_refresh,
    }


def trigger_ci_job(test_class_names: list[str], shard_count: int, ci_client) -> str:
    """Stage 7: queue the validated test classes as a sharded CI job.
    ci_client is an injected wrapper around your CI provider's API
    (GitHub Actions, Jenkins, Azure DevOps — see ci-cd/ for reference
    pipeline configs)."""
    return ci_client.trigger_workflow(
        workflow="run-generated-suite",
        inputs={"test_classes": ",".join(test_class_names), "shard_count": shard_count},
    )


def interpret_results_with_retry_policy(first_attempt_results: dict,
                                          retry_attempt_results: dict | None) -> dict:
    """
    Stage 8: applies the fixed one-retry policy from Ch.70 — a test that
    fails identically on both attempts is a real failure; one that fails
    once and passes on retry is a flake candidate, not a failure.
    """
    final_results = {}
    for test_name, first_result in first_attempt_results.items():
        if first_result["passed"]:
            final_results[test_name] = {"status": "passed", "flake_candidate": False}
            continue

        retry_result = (retry_attempt_results or {}).get(test_name)
        if retry_result and retry_result["passed"]:
            final_results[test_name] = {"status": "passed", "flake_candidate": True}
        else:
            final_results[test_name] = {
                "status": "failed",
                "flake_candidate": False,
                "evidence": first_result.get("evidence"),
            }
    return final_results


def shard_tests_by_hash(test_names: list[str], shard_count: int) -> dict[int, list[str]]:
    """Simple hash-based sharding for parallel execution (Ch.85, Ch.85.6 pattern)."""
    shards = {i: [] for i in range(shard_count)}
    for name in test_names:
        shard_index = hash(name) % shard_count
        shards[shard_index].append(name)
    return shards
