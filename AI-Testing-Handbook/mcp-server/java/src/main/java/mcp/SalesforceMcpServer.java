package mcp;

import com.fasterxml.jackson.databind.ObjectMapper;
import io.modelcontextprotocol.server.McpServer;
import io.modelcontextprotocol.server.McpServerFeatures;
import io.modelcontextprotocol.server.transport.StdioServerTransportProvider;
import io.modelcontextprotocol.spec.McpSchema;

import java.util.List;
import java.util.Map;

/**
 * SalesforceMcpServer — Java counterpart to mcp-server/python/server.py,
 * exposing the same three tools (query_records, run_apex_tests,
 * describe_object) for teams standardized on a JVM stack.
 *
 * Book Part: Part IV — MCP fundamentals, "build once, expose via either
 * language SDK" pattern.
 */
public class SalesforceMcpServer {

    public static void main(String[] args) throws Exception {
        SalesforceRestClient sfClient = new SalesforceRestClient(
                System.getenv("SF_INSTANCE_URL"),
                System.getenv("SF_ACCESS_TOKEN"));

        ObjectMapper mapper = new ObjectMapper();
        StdioServerTransportProvider transportProvider = new StdioServerTransportProvider(mapper);

        McpServer.sync(transportProvider)
                .serverInfo("salesforce-qa-mcp-server", "1.0.0")
                .tool(queryRecordsTool(sfClient))
                .tool(runApexTestsTool(sfClient))
                .tool(describeObjectTool(sfClient))
                .build();

        // Server runs until stdio is closed by the host application.
        Thread.currentThread().join();
    }

    private static McpServerFeatures.SyncToolSpecification queryRecordsTool(SalesforceRestClient sfClient) {
        McpSchema.Tool tool = new McpSchema.Tool(
                "query_records",
                "Run a read-only SOQL query against the connected Salesforce org. " +
                "Only SELECT queries are permitted; sharing rules and field-level " +
                "security of the connected user are enforced automatically.",
                """
                {"type": "object", "properties": {
                  "soql": {"type": "string"}
                }, "required": ["soql"]}
                """
        );
        return new McpServerFeatures.SyncToolSpecification(tool, (exchange, arguments) -> {
            String soql = ((String) arguments.get("soql")).strip();
            if (!soql.toUpperCase().startsWith("SELECT")) {
                return errorResult("Only SELECT queries are permitted by this tool.");
            }
            Map<String, Object> result = sfClient.query(soql);
            return textResult(result.toString());
        });
    }

    private static McpServerFeatures.SyncToolSpecification runApexTestsTool(SalesforceRestClient sfClient) {
        McpSchema.Tool tool = new McpSchema.Tool(
                "run_apex_tests",
                "Run one or more Apex test classes and return pass/fail results with " +
                "failure messages. The only tool in this server that triggers org-side execution.",
                """
                {"type": "object", "properties": {
                  "class_names": {"type": "array", "items": {"type": "string"}}
                }, "required": ["class_names"]}
                """
        );
        return new McpServerFeatures.SyncToolSpecification(tool, (exchange, arguments) -> {
            @SuppressWarnings("unchecked")
            List<String> classNames = (List<String>) arguments.get("class_names");
            Map<String, Object> result = sfClient.runApexTests(classNames);
            return textResult(result.toString());
        });
    }

    private static McpServerFeatures.SyncToolSpecification describeObjectTool(SalesforceRestClient sfClient) {
        McpSchema.Tool tool = new McpSchema.Tool(
                "describe_object",
                "Return field-level metadata (name, type, required) for a given sObject.",
                """
                {"type": "object", "properties": {
                  "object_name": {"type": "string"}
                }, "required": ["object_name"]}
                """
        );
        return new McpServerFeatures.SyncToolSpecification(tool, (exchange, arguments) -> {
            String objectName = (String) arguments.get("object_name");
            Map<String, Object> result = sfClient.describeObject(objectName);
            return textResult(result.toString());
        });
    }

    private static McpSchema.CallToolResult textResult(String text) {
        return new McpSchema.CallToolResult(List.of(new McpSchema.TextContent(text)), false);
    }

    private static McpSchema.CallToolResult errorResult(String text) {
        return new McpSchema.CallToolResult(List.of(new McpSchema.TextContent(text)), true);
    }
}
