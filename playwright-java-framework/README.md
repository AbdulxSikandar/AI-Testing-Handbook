# playwright-java-framework

**Book Part:** Part VI — building an AI-powered Playwright framework.
**Also demonstrates:** Part VIII, Ch.69 (code generation), Ch.72 (failure analysis), Ch.73 (defect filing).

## What's here

| File | Purpose |
|---|---|
| `src/main/java/ai/LocatorHealer.java` | Self-healing locator resolution with a prioritized strategy list and a heal-event log |
| `src/main/java/ai/ScreenshotAnalyzer.java` | Captures failure evidence (screenshot + logs) and sends it to a vision-capable LLM for classification |
| `src/main/java/ai/BugReporter.java` | Deduplicated automated Jira defect filing, with a per-run filing cap |
| `src/test/java/pages/OpportunityPage.java` | Example Page Object using `LocatorHealer` for every element |
| `src/test/java/suites/OpportunityStageUpdateTest.java` | End-to-end TestNG suite wiring all three `ai/` utilities together |

## Setup

```bash
# Requires Java 17+ and Maven 3.9+
mvn install
mvn exec:java -e -D exec.mainClass=com.microsoft.playwright.CLI -D exec.args="install"
```

## Running the example suite

```bash
mvn test \
  -Dsf.baseUrl=https://your-sandbox.lightning.force.com \
  -DCLASSIFIER_API_KEY=$CLASSIFIER_API_KEY
```

`CLASSIFIER_API_KEY` is optional — without it, evidence is still captured on
failure, but the AI classification step (`ScreenshotAnalyzer.classify`) is
skipped.

## Design notes

- **Healing is logged, not silent.** Every time a fallback locator strategy
  matches instead of the primary one, `HealingLog` records it. Review
  `elementsNeedingReview()` output periodically — an element that heals
  repeatedly needs its primary locator updated, not permanent reliance on
  the fallback (Handbook Ch.69, Failure Modes).
- **Classification and filing are separate stages.** `ScreenshotAnalyzer`
  only classifies; it does not decide whether to file a defect. That
  decision belongs to pipeline logic (see `qa-assistant/`), consistent with
  the stage-isolation principle in Ch.66.
- **The filing cap is real, not decorative.** `BugReporter` will refuse to
  file past `maxDefectsPerRun` and instead returns a `capReached` result —
  wire this to a human alert in production, per Ch.73.

## Extending this framework

To add a new Page Object, follow the `OpportunityPage` pattern: describe
every element as an `ElementDescriptor` with 2–3 strategies ordered from
most to least stable (ARIA role/label → `data-testid` → CSS), never a
single locator.
