"""
stage_11_defect_filing.py — Stage 11: deduplicated automated Jira defect
creation with a per-run filing cap.

Book Part: Part VIII, Ch.73. Python counterpart to
playwright-java-framework/src/main/java/ai/BugReporter.java — see that
file if your pipeline's filing logic lives in the Java layer instead.
"""

import hashlib


class DefectFiler:
    def __init__(self, jira_client, project_key: str, max_defects_per_run: int = 10):
        self.jira_client = jira_client
        self.project_key = project_key
        self.max_defects_per_run = max_defects_per_run
        self.filed_this_run = 0

    def file_or_update_defect(self, failure_context: dict) -> dict:
        if self.filed_this_run >= self.max_defects_per_run:
            return {"action": "cap_reached", "issue_key": None}

        signature = self._compute_signature(
            failure_context["testCaseId"], failure_context["assertionId"])
        existing_key = self._search_for_existing_issue(signature)

        if existing_key:
            self._add_evidence_comment(existing_key, failure_context)
            return {"action": "updated", "issue_key": existing_key}

        new_key = self._create_issue(failure_context, signature)
        self.filed_this_run += 1
        return {"action": "created", "issue_key": new_key}

    def _compute_signature(self, test_case_id: str, assertion_id: str) -> str:
        raw = f"{test_case_id}:{assertion_id}".encode()
        return "sig-" + hashlib.sha256(raw).hexdigest()[:12]

    def _search_for_existing_issue(self, signature: str) -> str | None:
        jql = f'project = {self.project_key} AND labels = "{signature}" AND status != Closed'
        results = self.jira_client.search_issues(jql, max_results=1)
        return results[0].key if results else None

    def _create_issue(self, failure_context: dict, signature: str) -> str:
        priority_map = {"P0": "Highest", "P1": "High", "P2": "Medium"}
        fields = {
            "project": {"key": self.project_key},
            "summary": self._truncate(
                f"{failure_context['testCaseTitle']} — {failure_context['failingAssertion']}", 100),
            "description": self._build_description(failure_context),
            "issuetype": {"name": "Bug"},
            "priority": {"name": priority_map.get(failure_context.get("priority", "P1"), "Medium")},
            "labels": [signature],
        }
        issue = self.jira_client.create_issue(fields=fields)
        return issue.key

    def _add_evidence_comment(self, issue_key: str, failure_context: dict) -> None:
        self.jira_client.add_comment(
            issue_key, "New occurrence: " + self._build_description(failure_context))

    def _build_description(self, failure_context: dict) -> str:
        return (
            f"Root cause hypothesis: {failure_context['rootCauseHypothesis']}\n"
            f"Source story: {failure_context['sourceStoryKey']}\n"
            f"Generated test case: {failure_context['testCaseId']}\n"
            f"CI run: {failure_context['ciRunUrl']}"
        )

    def _truncate(self, text: str, max_len: int) -> str:
        return text if len(text) <= max_len else text[:max_len - 1] + "…"
