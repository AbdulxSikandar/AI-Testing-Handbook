# mcp-server

**Book Part:** Part IV — MCP fundamentals and building your own Salesforce MCP server.

Two independent, functionally equivalent implementations of the same MCP
server — one in Python, one in Java — each exposing three tools:

| Tool | Purpose |
|---|---|
| `query_records` | Read-only SOQL query (SELECT-only, enforced in code) |
| `run_apex_tests` | Trigger Apex test execution and return pass/fail + failure messages |
| `describe_object` | Return field metadata for a given sObject |

Pick whichever matches your team's stack — behavior is intentionally
identical so the choice is purely about language/tooling fit, per the
Handbook's "build once, expose via either SDK" note in Part IV.

## python/

```bash
cd python
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in SF_USERNAME / SF_PASSWORD / SF_SECURITY_TOKEN
python server.py
```

Connect from Claude Desktop/Code by adding this server to your MCP client
config, pointing at `python server.py` as a stdio-based server.

## java/

```bash
cd java
export SF_INSTANCE_URL=https://your-sandbox.my.salesforce.com
export SF_ACCESS_TOKEN=<a valid OAuth access token>
mvn package
java -jar target/salesforce-mcp-server-1.0.0.jar
```

The Java version expects an already-obtained OAuth access token (see
Handbook Ch.66 for the Hosted MCP / External Client App OAuth setup flow) —
it does not perform the OAuth handshake itself.

## Governance notes (Ch.66)

- Both servers default to **read-only** query access. `run_apex_tests` is
  the only tool that triggers org-side execution, and it's intentionally
  kept separate and clearly named so a connecting agent's tool-permission
  configuration can restrict it independently.
- Use a **scoped test/QA user** for the underlying Salesforce session in
  both implementations — never an admin account.
- Every tool call should be logged at the transport layer in production;
  neither implementation includes logging middleware by default — add it
  before connecting to anything beyond a personal sandbox.
