package ai;

import com.fasterxml.jackson.databind.ObjectMapper;
import okhttp3.*;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.Base64;
import java.util.List;
import java.util.Map;

/**
 * BugReporter implements the deduplicated automated-defect-filing pattern
 * from Handbook Part VIII, Ch.73: before filing a new Jira defect, it
 * searches for an existing open issue with a matching failure signature.
 * A match adds a comment with new evidence instead of opening a duplicate.
 *
 * A per-run cap protects against a systemic outage flooding the tracker
 * with tickets (see Ch.73 "Failure Modes": runaway filing on a systemic
 * outage).
 */
public class BugReporter {

    private final OkHttpClient httpClient;
    private final ObjectMapper objectMapper;
    private final String jiraBaseUrl;
    private final String jiraAuthHeader; // Basic base64(email:apiToken)
    private final String projectKey;
    private final int maxDefectsPerRun;

    private int filedThisRun = 0;

    public BugReporter(String jiraBaseUrl, String email, String apiToken,
                        String projectKey, int maxDefectsPerRun) {
        this.httpClient = new OkHttpClient();
        this.objectMapper = new ObjectMapper();
        this.jiraBaseUrl = jiraBaseUrl;
        this.jiraAuthHeader = "Basic " + Base64.getEncoder()
                .encodeToString((email + ":" + apiToken).getBytes(StandardCharsets.UTF_8));
        this.projectKey = projectKey;
        this.maxDefectsPerRun = maxDefectsPerRun;
    }

    /**
     * Files a new defect or updates an existing one if a matching signature
     * is found among open issues. Returns the result including whether a
     * cap was hit (in which case nothing is filed and a human should be alerted).
     */
    public FilingResult fileOrUpdateDefect(FailureContext failure) throws IOException {
        if (filedThisRun >= maxDefectsPerRun) {
            return FilingResult.capReached(maxDefectsPerRun);
        }

        String signature = computeSignature(failure.testCaseId(), failure.assertionId());
        String existingIssueKey = searchForExistingIssue(signature);

        if (existingIssueKey != null) {
            addEvidenceComment(existingIssueKey, failure);
            return FilingResult.updated(existingIssueKey);
        }

        String newIssueKey = createIssue(failure, signature);
        filedThisRun++;
        return FilingResult.created(newIssueKey);
    }

    /** Stable, tunable signature — see Handbook Ch.73 "Design Trade-offs" on granularity. */
    private String computeSignature(String testCaseId, String assertionId) {
        try {
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            byte[] hash = digest.digest((testCaseId + ":" + assertionId).getBytes(StandardCharsets.UTF_8));
            StringBuilder hex = new StringBuilder();
            for (int i = 0; i < 6; i++) {
                hex.append(String.format("%02x", hash[i]));
            }
            return "sig-" + hex;
        } catch (Exception e) {
            throw new RuntimeException("Failed to compute failure signature", e);
        }
    }

    private String searchForExistingIssue(String signature) throws IOException {
        String jql = String.format(
                "project = %s AND labels = \"%s\" AND status != Closed",
                projectKey, signature);
        HttpUrl url = HttpUrl.parse(jiraBaseUrl + "/rest/api/3/search").newBuilder()
                .addQueryParameter("jql", jql)
                .addQueryParameter("maxResults", "1")
                .build();

        Request request = new Request.Builder().url(url).addHeader("Authorization", jiraAuthHeader).get().build();
        try (Response response = httpClient.newCall(request).execute()) {
            if (!response.isSuccessful() || response.body() == null) return null;
            Map<String, Object> parsed = objectMapper.readValue(response.body().string(), Map.class);
            List<Map<String, Object>> issues = (List<Map<String, Object>>) parsed.get("issues");
            if (issues != null && !issues.isEmpty()) {
                return (String) issues.get(0).get("key");
            }
        }
        return null;
    }

    private String createIssue(FailureContext failure, String signature) throws IOException {
        Map<String, Object> fields = Map.of(
                "project", Map.of("key", projectKey),
                "summary", truncate(failure.testCaseTitle() + " — " + failure.failingAssertion(), 100),
                "description", buildDescription(failure),
                "issuetype", Map.of("name", "Bug"),
                "priority", Map.of("name", mapPriority(failure.priority())),
                "labels", List.of(signature)
        );
        Map<String, Object> body = Map.of("fields", fields);

        Request request = new Request.Builder()
                .url(jiraBaseUrl + "/rest/api/3/issue")
                .addHeader("Authorization", jiraAuthHeader)
                .addHeader("Content-Type", "application/json")
                .post(RequestBody.create(objectMapper.writeValueAsString(body), MediaType.parse("application/json")))
                .build();

        try (Response response = httpClient.newCall(request).execute()) {
            if (!response.isSuccessful() || response.body() == null) {
                throw new IOException("Failed to create Jira issue: HTTP " + response.code());
            }
            Map<String, Object> parsed = objectMapper.readValue(response.body().string(), Map.class);
            return (String) parsed.get("key");
        }
    }

    private void addEvidenceComment(String issueKey, FailureContext failure) throws IOException {
        Map<String, Object> body = Map.of("body", "New occurrence: " + buildDescription(failure));
        Request request = new Request.Builder()
                .url(jiraBaseUrl + "/rest/api/3/issue/" + issueKey + "/comment")
                .addHeader("Authorization", jiraAuthHeader)
                .addHeader("Content-Type", "application/json")
                .post(RequestBody.create(objectMapper.writeValueAsString(body), MediaType.parse("application/json")))
                .build();
        try (Response response = httpClient.newCall(request).execute()) {
            if (!response.isSuccessful()) {
                throw new IOException("Failed to add comment to " + issueKey + ": HTTP " + response.code());
            }
        }
    }

    private String buildDescription(FailureContext failure) {
        return String.format(
                "Root cause hypothesis: %s%nSource story: %s%nGenerated test case: %s%nCI run: %s",
                failure.rootCauseHypothesis(), failure.sourceStoryKey(), failure.testCaseId(), failure.ciRunUrl());
    }

    private String mapPriority(String priority) {
        return switch (priority) {
            case "P0" -> "Highest";
            case "P1" -> "High";
            default -> "Medium";
        };
    }

    private String truncate(String s, int max) {
        return s.length() <= max ? s : s.substring(0, max - 1) + "…";
    }

    // ---- Supporting types ----

    public record FailureContext(String testCaseId, String testCaseTitle, String assertionId,
                                  String failingAssertion, String rootCauseHypothesis,
                                  String sourceStoryKey, String ciRunUrl, String priority) {}

    public record FilingResult(String action, String issueKey, boolean capReached) {
        public static FilingResult created(String key) { return new FilingResult("created", key, false); }
        public static FilingResult updated(String key) { return new FilingResult("updated", key, false); }
        public static FilingResult capReached(int cap) {
            return new FilingResult("cap_reached", null, true);
        }
    }
}
