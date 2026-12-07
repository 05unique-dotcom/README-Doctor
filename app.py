import hmac
import os

from flask import Flask, jsonify, request

import agent
from config import health, start

start(dict(os.environ))

app = Flask(__name__)
VERSION = "1.0.0"

PAGE = """<!doctype html><meta name=viewport content="width=device-width,initial-scale=1">
<title>README Doctor</title>
<body style="font-family:sans-serif;max-width:640px;margin:1rem auto;padding:0 1rem">
<h2>README Doctor</h2>
<input id=tok type=password placeholder="Access token" style="width:100%;margin:4px 0;padding:8px">
<input id=repo placeholder="owner/name" style="width:100%;margin:4px 0;padding:8px">
<button onclick=audit()>Audit</button>
<pre id=out style="white-space:pre-wrap"></pre>
<button id=ok onclick=approve() hidden>Approve and open PR</button>
<script>
let pid=null;
const h=()=>({"Content-Type":"application/json","Authorization":"Bearer "+tok.value});
async function audit(){
  out.textContent="Working...";ok.hidden=true;
  const r=await fetch("/api/audit",{method:"POST",headers:h(),body:JSON.stringify({repo:repo.value})});
  const d=await r.json();
  if(!r.ok){out.textContent="Error: "+d.error;return}
  pid=d.id;ok.hidden=false;
  out.textContent="Score: "+d.score_before+" -> "+d.score_after+"\\nRemaining problems: "+(d.problems_after.join(", ")||"none")+"\\n\\n"+d.draft;
}
async function approve(){
  ok.hidden=true;
  const r=await fetch("/api/approve",{method:"POST",headers:h(),body:JSON.stringify({id:pid})});
  const d=await r.json();
  out.textContent=r.ok?"PR opened: "+d.pr_url:"Error: "+d.error;
}
</script>"""


def authed() -> bool:
    expected = os.environ.get("MCP_AUTH_TOKEN", "")
    given = request.headers.get("Authorization", "").removeprefix("Bearer ")
    return bool(expected) and hmac.compare_digest(given, expected)


@app.get("/")
def index():
    return PAGE


@app.get("/health")
def health_route():
    code, body = health(
        {
            "groq_key": lambda: bool(os.environ.get("GROQ_API_KEY")),
            "github_token": lambda: bool(os.environ.get("GITHUB_TOKEN")),
        },
        VERSION,
    )
    return jsonify(body), code


@app.post("/api/audit")
def audit_route():
    if not authed():
        return jsonify(error="unauthorized"), 401
    repo = (request.get_json(silent=True) or {}).get("repo", "")
    try:
        return jsonify(agent.audit(repo))
    except ValueError as e:
        return jsonify(error=str(e)), 400
    except Exception as e:
        return jsonify(error=type(e).__name__), 502


@app.post("/api/approve")
def approve_route():
    if not authed():
        return jsonify(error="unauthorized"), 401
    pid = (request.get_json(silent=True) or {}).get("id", "")
    try:
        return jsonify(pr_url=agent.approve(pid))
    except KeyError as e:
        return jsonify(error=str(e.args[0])), 404
    except Exception as e:
        return jsonify(error=type(e).__name__), 502


if __name__ == "__main__":
    app.run(port=int(os.environ.get("PORT", 5000)))