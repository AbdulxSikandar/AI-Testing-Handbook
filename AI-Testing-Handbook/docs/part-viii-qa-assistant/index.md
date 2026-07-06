# Part VIII — Build a Complete AI QA Assistant (Ch.66-74)

Markdown mirror index for the Part VIII `.docx` master.

| Chapter | Title | Repository Cross-Reference |
|---|---|---|
| 66 | System Architecture | `qa-assistant/README.md` (stage-to-chapter map), `qa-assistant/config/pipeline.yaml` |
| 67 | Reading and Understanding Jira Requirements | `qa-assistant/src/stages/stage_01_02_requirement_ingestion.py` |
| 68 | Automated Test Case Generation | `qa-assistant/src/stages/stage_03_04_test_case_generation.py` |
| 69 | Automated Playwright Java Code Generation | `qa-assistant/src/stages/stage_05_06_code_generation.py`, `playwright-java-framework/src/main/java/ai/LocatorHealer.java` |
| 70 | Test Execution Orchestration | `qa-assistant/src/stages/stage_07_08_execution_orchestration.py`, `ci-cd/` |
| 71 | Querying and Validating Salesforce Data | `qa-assistant/src/stages/stage_09_data_validation.py` |
| 72 | Screenshot Capture and Failure Analysis | `qa-assistant/src/stages/stage_10_failure_analysis.py`, `playwright-java-framework/src/main/java/ai/ScreenshotAnalyzer.java` |
| 73 | Automated Jira Defect Creation | `qa-assistant/src/stages/stage_11_defect_filing.py`, `playwright-java-framework/src/main/java/ai/BugReporter.java` |
| 74 | HTML Reporting and Stakeholder Email | `qa-assistant/src/stages/stage_12_reporting.py` |

Full chapter prose lives in the Part VIII `.docx` master
(`AI_Testing_Handbook_PartVIII_AI_QA_Assistant.docx`), including Appendix B's
full PROJ-4821 walkthrough, which `qa-assistant/src/orchestrator.py`'s
dry-run mode reproduces through Stage 6.
