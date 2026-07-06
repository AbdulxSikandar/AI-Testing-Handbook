package mcp;

import com.fasterxml.jackson.databind.ObjectMapper;
import okhttp3.*;

import java.io.IOException;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * SalesforceRestClient — thin wrapper around the Salesforce REST/Tooling
 * API used by SalesforceMcpServer. Mirrors the Python salesforce_tools.py
 * counterpart so both language SDKs expose identical tool behavior.
 *
 * Expects SF_INSTANCE_URL and SF_ACCESS_TOKEN to already be a valid,
 * scoped OAuth session (see Handbook Ch.66 on Hosted MCP OAuth setup) —
 * this class does not itself perform the OAuth handshake.
 */
public class SalesforceRestClient {

    private final OkHttpClient httpClient;
    private final ObjectMapper objectMapper;
    private final String instanceUrl;
    private final String accessToken;
    private static final String API_VERSION = "v60.0";

    public SalesforceRestClient(String instanceUrl, String accessToken) {
        this.httpClient = new OkHttpClient();
        this.objectMapper = new ObjectMapper();
        this.instanceUrl = instanceUrl;
        this.accessToken = accessToken;
    }

    public Map<String, Object> query(String soql) {
        HttpUrl url = HttpUrl.parse(instanceUrl + "/services/data/" + API_VERSION + "/query")
                .newBuilder()
                .addQueryParameter("q", soql)
                .build();
        return get(url);
    }

    public Map<String, Object> describeObject(String objectName) {
        HttpUrl url = HttpUrl.parse(
                instanceUrl + "/services/data/" + API_VERSION + "/sobjects/" + objectName + "/describe");
        Map<String, Object> raw = get(url);

        @SuppressWarnings("unchecked")
        List<Map<String, Object>> rawFields = (List<Map<String, Object>>) raw.get("fields");
        List<Map<String, Object>> simplified = rawFields.stream().map(f -> {
            Map<String, Object> field = new HashMap<>();
            field.put("name", f.get("name"));
            field.put("type", f.get("type"));
            field.put("label", f.get("label"));
            boolean nillable = Boolean.TRUE.equals(f.get("nillable"));
            boolean defaulted = Boolean.TRUE.equals(f.get("defaultedOnCreate"));
            field.put("required", !nillable && !defaulted);
            return field;
        }).toList();

        return Map.of("object", objectName, "fieldCount", simplified.size(), "fields", simplified);
    }

    public Map<String, Object> runApexTests(List<String> classNames) {
        try {
            String namesClause = String.join(",", classNames.stream().map(n -> "'" + n + "'").toList());
            Map<String, Object> classQuery = query(
                    "SELECT Id, Name FROM ApexClass WHERE Name IN (" + namesClause + ")");
            @SuppressWarnings("unchecked")
            List<Map<String, Object>> records = (List<Map<String, Object>>) classQuery.get("records");
            if (records.isEmpty()) {
                return Map.of("error", "No matching Apex classes found for: " + classNames);
            }
            String classIds = String.join(",", records.stream().map(r -> (String) r.get("Id")).toList());

            HttpUrl runUrl = HttpUrl.parse(
                    instanceUrl + "/services/data/" + API_VERSION + "/tooling/runTestsAsynchronous");
            RequestBody body = RequestBody.create(
                    objectMapper.writeValueAsString(Map.of("classids", classIds)),
                    MediaType.parse("application/json"));
            Request request = new Request.Builder()
                    .url(runUrl)
                    .addHeader("Authorization", "Bearer " + accessToken)
                    .addHeader("Content-Type", "application/json")
                    .post(body)
                    .build();

            String jobId;
            try (Response response = httpClient.newCall(request).execute()) {
                jobId = response.body().string().replaceAll("\"", "");
            }

            // Poll for completion (simplified — production code should cap wait time).
            Map<String, Object> results;
            while (true) {
                Thread.sleep(3000);
                Map<String, Object> statusResult = query(
                        "SELECT Status FROM AsyncApexJob WHERE Id = '" + jobId + "'");
                @SuppressWarnings("unchecked")
                List<Map<String, Object>> statusRecords = (List<Map<String, Object>>) statusResult.get("records");
                String status = (String) statusRecords.get(0).get("Status");
                if (List.of("Completed", "Failed", "Aborted").contains(status)) {
                    results = query(
                            "SELECT ApexClass.Name, MethodName, Outcome, Message FROM ApexTestResult " +
                            "WHERE AsyncApexJobId = '" + jobId + "'");
                    break;
                }
            }

            @SuppressWarnings("unchecked")
            List<Map<String, Object>> testResults = (List<Map<String, Object>>) results.get("records");
            long passed = testResults.stream().filter(r -> "Pass".equals(r.get("Outcome"))).count();
            List<Map<String, Object>> failed = testResults.stream()
                    .filter(r -> "Fail".equals(r.get("Outcome"))).toList();

            return Map.of(
                    "jobId", jobId,
                    "totalMethods", testResults.size(),
                    "passed", passed,
                    "failed", failed.size(),
                    "failures", failed
            );
        } catch (Exception e) {
            return Map.of("error", "Failed to run Apex tests: " + e.getMessage());
        }
    }

    private Map<String, Object> get(HttpUrl url) {
        Request request = new Request.Builder()
                .url(url)
                .addHeader("Authorization", "Bearer " + accessToken)
                .get()
                .build();
        try (Response response = httpClient.newCall(request).execute()) {
            if (!response.isSuccessful() || response.body() == null) {
                throw new IOException("Salesforce API call failed: HTTP " + response.code());
            }
            return objectMapper.readValue(response.body().string(), Map.class);
        } catch (IOException e) {
            throw new RuntimeException(e);
        }
    }
}
