# AI Testing Handbook — Companion Repository

Working, tested code for every example in **The Complete AI Testing Handbook for
Salesforce QA Engineers (2026 Edition)**. Each folder maps to a Part of the book;
each Part's chapter builds on the folder incrementally, so code here should always
match what's printed in the current edition of the `.docx` chapters in `/docs`.

## Repository ↔ Book Map

| Folder | Book Part | What's Here |
|---|---|---|
| `playwright-java-framework/` | Part VI | AI-powered Playwright framework: locator self-healing, screenshot failure analysis, automated bug reporting |
| `mcp-server/python/`, `mcp-server/java/` | Part IV | MCP server implementations (Python + Java) exposing Salesforce tools |
| `ai-agents/` | Part IV–V | Agent examples across three frameworks: CrewAI, AutoGen, OpenAI Agents SDK |
| `prompt-testing/` | Part II | Regression suites for prompt templates (detecting drift/regressions in LLM output) |
| `evaluation/` | Part III | Model/agent evaluation harnesses: DeepEval, LangSmith, RAGAS |
| `salesforce-examples/` | Part V & VII | Agentforce, FSC, Health Cloud, Experience Cloud test examples |
| `qa-assistant/` | Part VIII | The end-to-end 12-stage capstone AI QA Assistant |
| `docker/` | — | Containerized local dev environment for the MCP servers and qa-assistant |
| `ci-cd/` | Part VIII, Ch.70 | Reference CI/CD pipelines: GitHub Actions, Azure DevOps, Jenkins |
| `docs/` | All | Rendered book chapters (kept in sync with the `.docx` masters) |

## Getting Started

Each top-level folder has its own `README.md` with setup instructions specific to
that stack (Maven for Java, `pip`/`venv` for Python). There is no single
"install everything" script — treat each folder as an independent, runnable
project, exactly as it's presented in its corresponding chapter.

### Prerequisites by folder

| Folder | Requires |
|---|---|
| `playwright-java-framework/` | Java 17+, Maven 3.9+ |
| `mcp-server/python/` | Python 3.11+ |
| `mcp-server/java/` | Java 17+, Maven 3.9+ |
| `ai-agents/` | Python 3.11+ |
| `prompt-testing/`, `evaluation/` | Python 3.11+ |
| `salesforce-examples/` | Salesforce CLI (`sf`), a scratch org or sandbox |
| `qa-assistant/` | Python 3.11+, Docker (optional, for the full pipeline) |

## Versioning & Sync with the Book

Code in this repository is tagged by Part as chapters are finalized
(e.g., `part-iv-mcp`, `part-viii-qa-assistant`). If a code sample in the book
and this repository ever disagree, **the repository is the source of truth** —
book text is corrected against working code, not the other way around.

## Contributing / Reporting a Mismatch

Open an issue tagged with the Part and chapter number if you find a code sample
in the book that doesn't match what's here, or a bug in a working example.

## License

See `LICENSE`. Code samples are provided for educational use alongside the
Handbook; adapt before using in a production QA pipeline.
