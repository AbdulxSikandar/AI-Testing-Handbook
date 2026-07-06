"""
server.py — a minimal MCP server exposing Salesforce read/test tools,
built on the official `mcp` Python SDK.

Book Part: Part IV — MCP fundamentals and building your own MCP server.

This server exposes three tools:
  - query_records:   run a SOQL query (read-only)
  - run_apex_tests:   trigger Apex test execution and return results
  - describe_object:  return field metadata for a given sObject

Follows the Handbook's governance guidance (Ch.66, Part I appendix):
starts read-only by default; `run_apex_tests` is the only tool that
triggers org-side execution, and it's clearly separated from pure reads.
"""

import os
import asyncio
from typing import Any

from dotenv import load_dotenv
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

from salesforce_tools import SalesforceClient

load_dotenv()

app = Server("salesforce-qa-mcp-server")

sf_client = SalesforceClient(
    username=os.environ["SF_USERNAME"],
    password=os.environ["SF_PASSWORD"],
    security_token=os.environ.get("SF_SECURITY_TOKEN", ""),
    domain=os.environ.get("SF_DOMAIN", "test"),  # "test" = sandbox, "login" = production
)


@app.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="query_records",
            description=(
                "Run a read-only SOQL query against the connected Salesforce org. "
                "Only SELECT queries are permitted; the connected user's sharing "
                "rules and field-level security are enforced automatically."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "soql": {"type": "string", "description": "A SELECT-only SOQL query"},
                },
                "required": ["soql"],
            },
        ),
        Tool(
            name="run_apex_tests",
            description=(
                "Run one or more Apex test classes and return pass/fail results "
                "with failure messages. This is the only tool in this server that "
                "triggers org-side execution."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "class_names": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Apex test class names to run",
                    },
                },
                "required": ["class_names"],
            },
        ),
        Tool(
            name="describe_object",
            description="Return field-level metadata (name, type, required) for a given sObject.",
            inputSchema={
                "type": "object",
                "properties": {
                    "object_name": {"type": "string", "description": "API name, e.g. 'Opportunity'"},
                },
                "required": ["object_name"],
            },
        ),
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent]:
    if name == "query_records":
        soql = arguments["soql"].strip()
        if not soql.upper().startswith("SELECT"):
            return [TextContent(type="text", text="Error: only SELECT queries are permitted by this tool.")]
        result = sf_client.query(soql)
        return [TextContent(type="text", text=str(result))]

    if name == "run_apex_tests":
        class_names = arguments["class_names"]
        result = sf_client.run_apex_tests(class_names)
        return [TextContent(type="text", text=str(result))]

    if name == "describe_object":
        object_name = arguments["object_name"]
        result = sf_client.describe_object(object_name)
        return [TextContent(type="text", text=str(result))]

    return [TextContent(type="text", text=f"Unknown tool: {name}")]


async def main():
    async with stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())


if __name__ == "__main__":
    asyncio.run(main())
