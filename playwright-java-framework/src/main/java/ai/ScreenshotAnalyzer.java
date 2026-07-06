package ai;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.microsoft.playwright.Page;
import okhttp3.*;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Base64;
import java.util.Map;

/**
 * ScreenshotAnalyzer implements the evidence-capture and AI-classification
 * pattern from Handbook Part VIII, Ch.72: on a test failure, capture a
 * full-page screenshot plus console/network context, then send the bundle
 * to a vision-capable LLM for failure classification.
 *
 * This class deliberately does NOT decide what to do with the classification
 * (file a defect, mark as flaky, etc.) — see qa-assistant/src/stages for the
 * pipeline logic that consumes this output. Keeping this class single-purpose
 * (capture + classify) mirrors the stage-isolation principle from Ch.66.
 */
public class ScreenshotAnalyzer {

    private static final String CLASSIFY_PROMPT = """
        You are triaging a failed automated test. You are given:
        - The failing assertion and its expected vs. actual value
        - A screenshot at the point of failure (base64 image)
        - Console/network log excerpts

        Classify this failure into exactly one category:
        Real Defect | Environment/Data Issue | Flaky Locator | Test Script Defect | Ambiguous

        Respond ONLY with JSON: {"category": "...", "confidence": 0.0-1.0, "rootCauseHypothesis": "..."}
        """;

    private final OkHttpClient httpClient;
    private final ObjectMapper objectMapper;
    private final String apiUrl;
    private final String apiKey;

    public ScreenshotAnalyzer(String apiUrl, String apiKey) {
        this.httpClient = new OkHttpClient();
        this.objectMapper = new ObjectMapper();
        this.apiUrl = apiUrl;
        this.apiKey = apiKey;
    }

    /** Captures full evidence bundle for a failing test at the point of failure. */
    public EvidenceBundle captureEvidence(Page page, String testCaseId, String failingAssertion,
                                           Path evidenceDir) throws IOException {
        Files.createDirectories(evidenceDir);

        Path screenshotPath = evidenceDir.resolve(testCaseId + "-failure.png");
        page.screenshot(new Page.ScreenshotOptions()
                .setPath(screenshotPath)
                .setFullPage(true));

        String consoleLog = readSidecarLogIfPresent(evidenceDir, testCaseId, "console.log");
        String networkLog = readSidecarLogIfPresent(evidenceDir, testCaseId, "network.log");

        return new EvidenceBundle(testCaseId, failingAssertion, screenshotPath, consoleLog, networkLog);
    }

    /** Sends the evidence bundle to a vision-capable LLM and parses the classification. */
    public FailureClassification classify(EvidenceBundle bundle) throws IOException {
        byte[] imageBytes = Files.readAllBytes(bundle.screenshotPath());
        String base64Image = Base64.getEncoder().encodeToString(imageBytes);

        Map<String, Object> requestBody = Map.of(
                "model", "claude-sonnet-4-6",
                "max_tokens", 500,
                "messages", java.util.List.of(Map.of(
                        "role", "user",
                        "content", java.util.List.of(
                                Map.of("type", "text", "text", buildPromptText(bundle)),
                                Map.of("type", "image", "source", Map.of(
                                        "type", "base64", "media_type", "image/png", "data", base64Image))
                        )
                ))
        );

        String jsonBody = objectMapper.writeValueAsString(requestBody);
        Request request = new Request.Builder()
                .url(apiUrl)
                .addHeader("x-api-key", apiKey)
                .addHeader("Content-Type", "application/json")
                .post(RequestBody.create(jsonBody, MediaType.parse("application/json")))
                .build();

        try (Response response = httpClient.newCall(request).execute()) {
            if (!response.isSuccessful() || response.body() == null) {
                throw new IOException("Classification API call failed: HTTP " + response.code());
            }
            String responseText = extractTextFromResponse(response.body().string());
            return parseClassification(responseText);
        }
    }

    private String buildPromptText(EvidenceBundle bundle) {
        return CLASSIFY_PROMPT
                + "\n\nFailing assertion: " + bundle.failingAssertion()
                + "\nConsole log: " + (bundle.consoleLog() != null ? bundle.consoleLog() : "(not captured)")
                + "\nNetwork log: " + (bundle.networkLog() != null ? bundle.networkLog() : "(not captured)");
    }

    @SuppressWarnings("unchecked")
    private String extractTextFromResponse(String rawJson) throws IOException {
        Map<String, Object> parsed = objectMapper.readValue(rawJson, Map.class);
        var content = (java.util.List<Map<String, Object>>) parsed.get("content");
        for (Map<String, Object> block : content) {
            if ("text".equals(block.get("type"))) {
                return (String) block.get("text");
            }
        }
        throw new IOException("No text block found in classification response");
    }

    private FailureClassification parseClassification(String jsonText) throws IOException {
        String cleaned = jsonText.strip()
                .replaceAll("^```json", "")
                .replaceAll("```$", "")
                .strip();
        Map<String, Object> parsed = objectMapper.readValue(cleaned, Map.class);
        return new FailureClassification(
                (String) parsed.get("category"),
                ((Number) parsed.get("confidence")).doubleValue(),
                (String) parsed.get("rootCauseHypothesis"));
    }

    private String readSidecarLogIfPresent(Path dir, String testCaseId, String suffix) {
        Path candidate = dir.resolve(testCaseId + "-" + suffix);
        try {
            return Files.exists(candidate) ? Files.readString(candidate) : null;
        } catch (IOException e) {
            return null;
        }
    }

    // ---- Supporting types ----

    public record EvidenceBundle(String testCaseId, String failingAssertion,
                                  Path screenshotPath, String consoleLog, String networkLog) {}

    public record FailureClassification(String category, double confidence, String rootCauseHypothesis) {
        /** Only "Real Defect" classifications above this confidence should auto-file (Ch.73). */
        public boolean shouldAutoFile(double threshold) {
            return "Real Defect".equals(category) && confidence >= threshold;
        }
    }
}
