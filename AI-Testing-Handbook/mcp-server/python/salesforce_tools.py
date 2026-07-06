"""
salesforce_tools.py — thin wrapper around simple-salesforce implementing
the three operations the MCP server exposes: query, run Apex tests, and
describe an object's fields.

Kept deliberately separate from server.py (Book Part IV: "the MCP transport
layer and the domain logic should be independently testable" — the same
stage-isolation principle used throughout Part VIII).
"""

from typing import Any
from simple_salesforce import Salesforce
import time


class SalesforceClient:
    def __init__(self, username: str, password: str, security_token: str, domain: str = "test"):
        self.sf = Salesforce(
            username=username,
            password=password,
            security_token=security_token,
            domain=domain,
        )

    def query(self, soql: str) -> dict[str, Any]:
        """Runs a SOQL query and returns records as a list of dicts."""
        result = self.sf.query_all(soql)
        records = [
            {k: v for k, v in record.items() if k != "attributes"}
            for record in result["records"]
        ]
        return {"totalSize": result["totalSize"], "records": records}

    def run_apex_tests(self, class_names: list[str], poll_interval_sec: int = 3,
                        timeout_sec: int = 300) -> dict[str, Any]:
        """
        Triggers an async Apex test run via the Tooling API and polls until
        completion. Returns a summary with pass/fail counts and per-method
        failure messages.
        """
        class_ids = self._resolve_class_ids(class_names)
        if not class_ids:
            return {"error": f"No matching Apex classes found for: {class_names}"}

        payload = {"classids": ",".join(class_ids)}
        run_result = self.sf.restful(
            "tooling/runTestsAsynchronous", method="POST", data=payload
        )
        job_id = run_result if isinstance(run_result, str) else run_result.get("id")

        elapsed = 0
        while elapsed < timeout_sec:
            status = self.sf.query(
                f"SELECT Status FROM AsyncApexJob WHERE Id = '{job_id}'"
            )
            job_status = status["records"][0]["Status"]
            if job_status in ("Completed", "Failed", "Aborted"):
                break
            time.sleep(poll_interval_sec)
            elapsed += poll_interval_sec

        results = self.sf.query(
            f"SELECT ApexClass.Name, MethodName, Outcome, Message, StackTrace "
            f"FROM ApexTestResult WHERE AsyncApexJobId = '{job_id}'"
        )

        passed = sum(1 for r in results["records"] if r["Outcome"] == "Pass")
        failed = [r for r in results["records"] if r["Outcome"] == "Fail"]

        return {
            "jobId": job_id,
            "totalMethods": results["totalSize"],
            "passed": passed,
            "failed": len(failed),
            "failures": [
                {
                    "class": f["ApexClass"]["Name"],
                    "method": f["MethodName"],
                    "message": f["Message"],
                }
                for f in failed
            ],
        }

    def describe_object(self, object_name: str) -> dict[str, Any]:
        """Returns simplified field metadata for a given sObject."""
        describe = getattr(self.sf, object_name).describe()
        fields = [
            {
                "name": f["name"],
                "type": f["type"],
                "required": (not f["nillable"]) and not f["defaultedOnCreate"],
                "label": f["label"],
            }
            for f in describe["fields"]
        ]
        return {"object": object_name, "fieldCount": len(fields), "fields": fields}

    def _resolve_class_ids(self, class_names: list[str]) -> list[str]:
        names_clause = ",".join(f"'{n}'" for n in class_names)
        result = self.sf.query(
            f"SELECT Id, Name FROM ApexClass WHERE Name IN ({names_clause})"
        )
        return [r["Id"] for r in result["records"]]
