package suites;

import ai.LocatorHealer;
import ai.ScreenshotAnalyzer;
import com.microsoft.playwright.*;
import org.testng.annotations.*;
import pages.OpportunityPage;

import java.nio.file.Path;

import static org.testng.Assert.assertTrue;

/**
 * OpportunityStageUpdateTest mirrors the generated test shown in Handbook
 * Part VIII, Ch.69 — a boundary case for Closed Won validation — but here
 * it's wired to the actual self-healing and failure-analysis utilities from
 * src/main/java/ai, rather than shown as an illustrative snippet.
 *
 * Run with: mvn test -Dtest=OpportunityStageUpdateTest
 * (requires a reachable Salesforce sandbox URL configured via -Dsf.baseUrl)
 */
public class OpportunityStageUpdateTest {

    private Playwright playwright;
    private Browser browser;
    private BrowserContext context;
    private Page page;
    private LocatorHealer.HealingLog healingLog;
    private ScreenshotAnalyzer analyzer;

    @BeforeClass
    public void setUp() {
        playwright = Playwright.create();
        browser = playwright.chromium().launch(
                new BrowserType.LaunchOptions().setHeadless(true));
        healingLog = new LocatorHealer.HealingLog();
        analyzer = new ScreenshotAnalyzer(
                System.getenv().getOrDefault("CLASSIFIER_API_URL", "https://api.anthropic.com/v1/messages"),
                System.getenv("CLASSIFIER_API_KEY"));
    }

    @BeforeMethod
    public void newContext() {
        context = browser.newContext(new Browser.NewContextOptions()
                .setBaseURL(System.getProperty("sf.baseUrl", "https://your-instance.lightning.force.com")));
        page = context.newPage();
    }

    @Test(description = "Closed Won requires a non-zero Amount and a Close Date")
    public void closedWonRequiresAmountAndCloseDate() {
        OpportunityPage oppPage = new OpportunityPage(page, healingLog);
        oppPage.navigateToNew();
        oppPage.setName("AutoQA Test Opp");
        oppPage.setStage("Closed Won");
        oppPage.clickSave();

        assertTrue(oppPage.getFieldError("Amount").contains("required for Closed Won"),
                "Expected a required-field validation error on Amount when closing as Closed Won");
    }

    @Test(description = "Boundary case: Amount = 0 should be treated as missing, not valid")
    public void closedWonRejectsZeroAmount() {
        OpportunityPage oppPage = new OpportunityPage(page, healingLog);
        oppPage.navigateToNew();
        oppPage.setName("AutoQA Boundary Test Opp");
        oppPage.setStage("Closed Won");
        oppPage.setAmount("0");
        oppPage.clickSave();

        assertTrue(oppPage.getFieldError("Amount").contains("required for Closed Won"),
                "Amount = 0 should not satisfy the 'Amount required' validation rule — " +
                "this is the exact boundary defect walked through in Handbook Part VIII, Appendix B");
    }

    @AfterMethod
    public void captureEvidenceOnFailure(org.testng.ITestResult result) {
        if (result.getStatus() == org.testng.ITestResult.FAILURE) {
            try {
                Path evidenceDir = Path.of("test-output", "evidence");
                var bundle = analyzer.captureEvidence(
                        page, result.getMethod().getMethodName(),
                        result.getThrowable() != null ? result.getThrowable().getMessage() : "unknown",
                        evidenceDir);
                System.out.println("Evidence captured at: " + bundle.screenshotPath());
                // Classification call is optional in local dev; requires CLASSIFIER_API_KEY.
                if (System.getenv("CLASSIFIER_API_KEY") != null) {
                    var classification = analyzer.classify(bundle);
                    System.out.printf("Failure classified as: %s (confidence %.2f)%n",
                            classification.category(), classification.confidence());
                }
            } catch (Exception e) {
                System.err.println("Evidence capture failed: " + e.getMessage());
            }
        }
        context.close();
    }

    @AfterClass
    public void tearDown() {
        // Flag any element that needed healing 3+ times across the run —
        // a signal its primary locator should be updated (Ch.69 checklist).
        healingLog.elementsNeedingReview(3)
                .forEach(name -> System.out.println("[REVIEW] Locator for '" + name + "' healed repeatedly."));
        browser.close();
        playwright.close();
    }
}
