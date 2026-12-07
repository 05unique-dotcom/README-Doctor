# README Doctor

An AI agent that audits a repository's README, drafts fixes, scores them, and opens one pull request only after human approval.

## Architecture

- `tools.py`: three tools (fetch README, propose improved README, open PR)
- `mcp_server.py`: exposes the tools as an MCP server with bearer-token auth
- `agent.py`: audits a repo, scores the draft, holds it until approval
- `review.py`: checks a README for missing sections, demo link, leaked secrets
- `config.py`: refuses to start in production with unsafe config; health checks
- `app.py`: Flask UI and API (`/api/audit`, `/api/approve`, `/health`)

Flow: audit, review score, human approval, exactly one PR.

## Run locally

    pip install -r requirements.txt
    export GROQ_API_KEY=... GITHUB_TOKEN=... MCP_AUTH_TOKEN=...
    python app.py

MCP server: `uvicorn mcp_server:app`

## Configuration

| Variable | Purpose |
| --- | --- |
| APP_ENV | `development` (default) or `production` |
| DEBUG | must be off in production |
| GROQ_API_KEY | model access |
| GITHUB_TOKEN | fine-grained token (Contents + Pull requests) |
| MCP_AUTH_TOKEN | access token for the API and MCP server |
| ALLOWED_ORIGINS | required in production, no `*` |

## Demo

Live: https://YOUR-RENDER-URL.onrender.com

One real task end to end: audit a repo, review the score, approve, one PR opened.

## License

MIT