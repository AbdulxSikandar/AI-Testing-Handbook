"""
stage_12_reporting.py — Stage 12: assembles the HTML run report and sends
the stakeholder summary email, closing the pipeline.

Book Part: Part VIII, Ch.74.
"""

HTML_REPORT_TEMPLATE = """<!DOCTYPE html>
<html>
<head><meta charset="utf-8"><title>QA Run Summary — {story_key}</title></head>
<body style="font-family: -apple-system, sans-serif; max-width: 800px; margin: auto;">
  <h1>QA Run Summary — {story_key}: {story_title}</h1>
  <p><strong>Result:</strong> {pass_count}/{total_count} passed</p>
  <p><strong>New/updated defects:</strong> {defect_count}</p>
  <p><strong>Requirement coverage:</strong> {ac_coverage_percent}% of acceptance criteria</p>

  {blocking_defects_html}

  <h2>Requirement Coverage</h2>
  <table border="1" cellpadding="6" style="border-collapse: collapse;">
    <tr><th>AC ID</th><th>Test Case(s)</th><th>Result</th></tr>
    {coverage_rows_html}
  </table>

  <h2>Test Execution Detail</h2>
  <table border="1" cellpadding="6" style="border-collapse: collapse;">
    <tr><th>Test Case</th><th>Status</th><th>Evidence</th></tr>
    {test_detail_rows_html}
  </table>
</body>
</html>
"""

EMAIL_TEMPLATE = """Subject: QA Run Summary — {story_key}: {story_title}

Hi {recipient_name},

The automated QA pipeline completed for {story_key}.

  Result:        {pass_count}/{total_count} passed
  New defects:   {defect_count} (see links below)
  Coverage:      {ac_coverage_percent}% of acceptance criteria
{defect_list_text}
Full technical report: {report_url}
"""


def build_html_report(run_summary: dict) -> str:
    blocking = [d for d in run_summary["defects"] if d.get("priority") == "P0"]
    blocking_html = ""
    if blocking:
        items = "".join(f"<li><b>{d['key']}</b>: {d['summary']}</li>" for d in blocking)
        blocking_html = (
            f'<div style="background:#fee;border:2px solid #c00;padding:10px;">'
            f'<strong>Blocking-severity defects:</strong><ul>{items}</ul></div>'
        )

    coverage_rows = "".join(
        f"<tr><td>{c['acId']}</td><td>{', '.join(c['testCaseIds'])}</td><td>{c['result']}</td></tr>"
        for c in run_summary["coverage"]
    )
    detail_rows = "".join(
        f"<tr><td>{t['testCaseId']}</td><td>{t['status']}</td>"
        f"<td>{'<a href=' + chr(34) + t['evidenceUrl'] + chr(34) + '>evidence</a>' if t.get('evidenceUrl') else '-'}</td></tr>"
        for t in run_summary["testDetails"]
    )

    return HTML_REPORT_TEMPLATE.format(
        story_key=run_summary["storyKey"],
        story_title=run_summary["storyTitle"],
        pass_count=run_summary["passCount"],
        total_count=run_summary["totalCount"],
        defect_count=len(run_summary["defects"]),
        ac_coverage_percent=run_summary["acCoveragePercent"],
        blocking_defects_html=blocking_html,
        coverage_rows_html=coverage_rows,
        test_detail_rows_html=detail_rows,
    )


def build_stakeholder_email(run_summary: dict, recipient_name: str, report_url: str) -> str:
    defect_list_text = ""
    if run_summary["defects"]:
        defect_list_text = "\nDefects requiring attention:\n" + "\n".join(
            f"  - {d['key']}: {d['summary']}" for d in run_summary["defects"]
        ) + "\n"

    return EMAIL_TEMPLATE.format(
        story_key=run_summary["storyKey"],
        story_title=run_summary["storyTitle"],
        recipient_name=recipient_name,
        pass_count=run_summary["passCount"],
        total_count=run_summary["totalCount"],
        defect_count=len(run_summary["defects"]),
        ac_coverage_percent=run_summary["acCoveragePercent"],
        defect_list_text=defect_list_text,
        report_url=report_url,
    )


def resolve_distribution_list(story_key: str, jira_client) -> list[str]:
    """Resolves the distribution list dynamically from current story
    watchers/assignee (Ch.74 Design Trade-offs: avoid a stale one-time
    snapshot)."""
    issue = jira_client.issue(story_key)
    recipients = set()
    if issue.fields.assignee:
        recipients.add(issue.fields.assignee.emailAddress)
    if issue.fields.reporter:
        recipients.add(issue.fields.reporter.emailAddress)
    for watcher in jira_client.watchers(story_key).watchers:
        recipients.add(watcher.emailAddress)
    return sorted(recipients)


def should_send_email(run_summary: dict, send_only_on_blocking_defects: bool) -> bool:
    if not send_only_on_blocking_defects:
        return True
    return any(d.get("priority") == "P0" for d in run_summary["defects"])
