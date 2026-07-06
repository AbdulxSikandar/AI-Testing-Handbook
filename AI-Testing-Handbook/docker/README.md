# docker

Containerized local dev environment for the `mcp-server/python` server and
the `qa-assistant` pipeline.

## Quick start

```bash
cd docker
cp .env.example .env    # fill in real credentials
docker compose up mcp-server
# in another terminal:
docker compose run qa-assistant --issue-key PROJ-4821 --dry-run
```

## Files

| File | Purpose |
|---|---|
| `Dockerfile.mcp-server` | Builds the Python MCP server (`mcp-server/python/`) |
| `Dockerfile.qa-assistant` | Builds the `qa-assistant/` orchestrator |
| `docker-compose.yml` | Runs both together with shared env config |
| `.env.example` | Template for required credentials |

## Notes

- The MCP server communicates over stdio, so `docker compose up mcp-server`
  alone isn't how a real MCP client connects to it -- this container is
  for local testing/CI, not for exposing the server to Claude Desktop
  directly. For that, run `mcp-server/python/server.py` natively per its
  own README.
- Neither Dockerfile bakes in credentials -- everything comes from `.env`,
  consistent with the Handbook's governance guidance against embedding
  secrets in source control or images.
