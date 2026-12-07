# README Doctor

An AI‑driven agent that audits a repository’s README, drafts improvements, scores the changes, and opens **exactly one** pull request after a human approves the draft.

---

## Architecture

- **`tools.py`** – Implements three tools: fetch the current README, propose an improved README, and open a pull request.  
- **`mcp_server.py`** – Exposes the tools as an MCP server protected with bearer‑token authentication.  
- **`agent.py`** – Performs the audit, calculates the review score, and waits for human approval before creating a PR.  
- **`review.py`** – Checks a README for missing sections, a demo link, and accidental secret leakage.  
- **`config.py`** – Validates configuration at start‑up (refuses production start with unsafe settings) and provides health‑check utilities.  
- **`app.py`** – Flask UI and API exposing:
  - `POST /api/audit` – start an audit  
  - `POST /api/approve` – approve the drafted README  
  - `GET /health` – health status  

**Workflow:**  
1. Audit the repository.  
2. Review the draft and compute a score.  
3. Wait for human approval.  
4. Create **one** pull request containing the improved README.

---

## Run locally

```bash
pip install -r requirements.txt
export GROQ_API_KEY=... GITHUB_TOKEN=... MCP_AUTH_TOKEN=...
python app.py
```

To start the MCP server separately:

```bash
uvicorn mcp_server:app
```

---

## Configuration

| Variable          | Purpose                                                                 |
|-------------------|-------------------------------------------------------------------------|
| `APP_ENV`         | `development` (default) or `production`                                 |
| `DEBUG`           | Must be disabled in production                                          |
| `GROQ_API_KEY`    | API key for the language model                                          |
| `GITHUB_TOKEN`    | Fine‑grained token with **Contents** and **Pull requests** scopes       |
| `MCP_AUTH_TOKEN`  | Bearer token used by the API and the MCP server                         |
| `ALLOWED_ORIGINS` | Required in production; must not be a wildcard (`*`)                  |

The application refuses to start in production if any of the above are missing or unsafe.

---

## Demo

- **Live instance:** https://readme-doctor.onrender.com/  
- Example end‑to‑end task: audit a repository, view the review score, approve the draft, and observe a single PR being opened.

---

## License

MIT © 2024 05unique‑dotcom.