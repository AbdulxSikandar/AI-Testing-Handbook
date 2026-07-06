"""
stage_09_data_validation.py — Stage 9: independent SOQL-based post-condition
validation, run after a test's UI steps complete.

Book Part: Part VIII, Ch.71.
"""

import time


def validate_post_conditions(test_case_id: str, validation_spec: dict, sf_client,
                              poll_interval_sec: int = 2, poll_timeout_sec: int = 30) -> list[dict]:
    """
    Runs every SOQL assertion defined for a test case, with poll-and-retry
    to tolerate async Apex/Flow completion (Ch.71 Failure Modes: 'query
    timing race').
    """
    results = []
    for assertion in validation_spec["assertions"]:
        record = _poll_for_query_result(
            sf_client, assertion["soql"], poll_interval_sec, poll_timeout_sec)
        passed = _compare_with_tolerance(record, assertion["expected"], assertion.get("tolerance"))
        results.append({
            "assertionId": assertion["id"],
            "pass": passed,
            "record": record,
        })
    return results


def _poll_for_query_result(sf_client, soql: str, interval_sec: int, timeout_sec: int) -> dict | None:
    elapsed = 0
    while elapsed < timeout_sec:
        result = sf_client.query(soql)
        if result.get("records"):
            return result["records"][0]
        time.sleep(interval_sec)
        elapsed += interval_sec
    return None


def _compare_with_tolerance(actual_record: dict | None, expected: dict, tolerance: dict | None) -> bool:
    if actual_record is None:
        return False

    for field, expected_value in expected.items():
        actual_value = actual_record.get(field)
        if tolerance and field in tolerance:
            if actual_value is None or abs(actual_value - expected_value) > tolerance[field]:
                return False
        else:
            if actual_value != expected_value:
                return False
    return True


def verify_test_data_cleanup(created_record_ids: list[str], sf_client) -> dict:
    """Confirms test-data cleanup succeeded post-run (Ch.71 Failure Modes:
    'orphaned test data accumulation'). Returns which records, if any,
    were NOT cleaned up."""
    if not created_record_ids:
        return {"all_clean": True, "remaining": []}

    ids_clause = ",".join(f"'{rid}'" for rid in created_record_ids)
    result = sf_client.query(f"SELECT Id FROM sobject WHERE Id IN ({ids_clause})")
    remaining_ids = [r["Id"] for r in result.get("records", [])]
    return {"all_clean": len(remaining_ids) == 0, "remaining": remaining_ids}
