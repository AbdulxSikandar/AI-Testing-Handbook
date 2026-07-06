# salesforce-examples

**Book Part:** Part V & VII — Agentforce, Financial Services Cloud, Health
Cloud, Experience Cloud, and other industry-specific test examples.

Each file here is a *runnable counterpart* to a specific test case or AI
prompt printed in the book — not a new example invented for the repo. Cross-
references are in each file's header comment.

| File | Book Reference |
|---|---|
| `agentforce/topic_config.json` + `agentforce_scope_tests.py` | Ch.86 — Agentforce scope-boundary and hallucination testing |
| `fsc/RelationshipGroupRollupTest.cls` | Part VII Ch.62 — FSC-01, FSC-02 (household rollup integrity) |
| `health-cloud/PhiFieldLevelSecurityTest.cls` | Part VII Ch.65 — HC-02, HC-09 (PHI field-level security, care-team scoping) |
| `experience-cloud/test_guest_access_exposure.py` | Part VII Ch.63 — EXP-01, EXP-02, EXP-08 (guest-user exposure) |

## Running the Apex tests

```bash
sf project deploy start -d salesforce-examples/fsc -d salesforce-examples/health-cloud -o your-sandbox-alias
sf apex run test --class-names RelationshipGroupRollupTest,PhiFieldLevelSecurityTest -o your-sandbox-alias --result-format human
```

Both `.cls` files assume supporting metadata already exists in your org
(FSC managed package objects, a `PersonAccount` record type, and
`Billing_User`/`Clinician_User` profiles) — they validate configuration,
they don't create it.

## Running the Experience Cloud guest-access suite

```bash
pip install playwright pytest pytest-playwright
playwright install chromium
pytest salesforce-examples/experience-cloud/test_guest_access_exposure.py \
  --base-url https://yourorg.my.site.com
```

**Replace the placeholder record IDs** (`KNOWN_CASE_ID_...`,
`KNOWN_INTERNAL_KNOWLEDGE_ARTICLE_ID`) with real IDs from test data seeded
specifically for this suite in a sandbox — never point this at production.

## Running the Agentforce scope tests

`agentforce_scope_tests.py` defines an abstract `AgentInvoker` — implement
it against your org's actual Agentforce API or a Playwright-driven chat
widget before running. See the file's docstring for the interface contract.

```bash
pip install pytest
pytest salesforce-examples/agentforce/agentforce_scope_tests.py
```
