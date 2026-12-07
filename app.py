import hmac
import os

from flask import Flask, jsonify, request

import agent
from config import health, start

start(dict(os.environ))

app = Flask(__name__)
VERSION = "1.0.0"


PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>README Doctor</title>
<style>
:root{--bg:#f6f7fb;--card:#fff;--text:#111827;--muted:#6b7280;--line:#e5e7eb;--brand:#2563eb;--ok:#16a34a}
@media(prefers-color-scheme:dark){:root{--bg:#0b0f19;--card:#141a29;--text:#e5e7eb;--muted:#9ca3af;--line:#27304a;--brand:#3b82f6}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--text);font:16px/1.5 system-ui,sans-serif}
.wrap{max-width:640px;margin:0 auto;padding:20px 16px 48px}
h1{font-size:1.6rem;margin:8px 0 4px}
.sub{color:var(--muted);margin:0 0 20px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px;margin-bottom:16px}
.step{display:flex;gap:8px;align-items:center;font-weight:600;margin-bottom:8px}
.num{background:var(--brand);color:#fff;border-radius:50%;width:24px;height:24px;display:grid;place-items:center;font-size:.8rem}
label{display:block;font-size:.85rem;color:var(--muted);margin:12px 0 4px}
input{width:100%;padding:12px;border:1px solid var(--line);border-radius:10px;background:var(--bg);color:var(--text);font-size:1rem}
button{width:100%;margin-top:14px;padding:13px;border:0;border-radius:10px;background:var(--brand);color:#fff;font-size:1rem;font-weight:600}
button:disabled{opacity:.5}
button.go{background:var(--ok)}
.scores{display:flex;gap:12px}
.score{flex:1;text-align:center;border:1px solid var(--line);border-radius:10px;padding:10px}
.score b{display:block;font-size:2rem}
.muted{color:var(--muted);font-size:.85rem}
.msg{padding:12px;border-radius:10px;margin-top:12px}
.err{background:#fee2e2;color:#991b1b}
.good{background:#dcfce7;color:#166534}
.good a{color:inherit;font-weight:600}
pre{white-space:pre-wrap;word-break:break-word;max-height:320px;overflow:auto;background:var(--bg);border:1px solid var(--line);border-radius:10px;padding:12px;font-size:.85rem}
[hidden]{display:none!important}
</style></head>
<body><div class="wrap">
<h1>README Doctor</h1>
<p class="sub">AI audits a README, drafts fixes, and opens one PR only after you approve.</p>

<div class="card">
  <div class="step"><span class="num">1</span>Audit a repo</div>
  <label for="tok">Access token</label>
  <input id="tok" type="password" autocomplete="off" placeholder="Your MCP_AUTH_TOKEN">
  <label for="repo">Repository</label>
  <input id="repo" placeholder="owner/name" autocapitalize="off" autocorrect="off">
  <button id="go" onclick="audit()">Audit README</button>
  <div id="status" class="msg" hidden></div>
</div>

<div class="card" id="result" hidden>
  <div class="step"><span class="num">2</span>Review the draft</div>
  <div class="scores">
    <div class="score"><span class="muted">Before</span><b id="sb">-</b></div>
    <div class="score"><span class="muted">After</span><b id="sa">-</b></div>
  </div>
  <p class="muted" id="left"></p>
  <pre id="draft"></pre>
  <div class="step" style="margin-top:14px"><span class="num">3</span>Approve</div>
  <button id="ok" class="go" onclick="approve()">Approve and open PR</button>
  <div id="done" class="msg" hidden></div>
</div>
</div>
<script>
const $=id=>document.getElementById(id);
const hdr=()=>({"Content-Type":"application/json","Authorization":"Bearer "+$("tok").value.trim()});
let pid=null;

function say(el,text,cls){el.className="msg "+cls;el.textContent=text;el.hidden=false;}

async function call(url,body){
  try{
    const r=await fetch(url,{method:"POST",headers:hdr(),body:JSON.stringify(body)});
    const d=await r.json().catch(()=>({}));
    return {ok:r.ok,data:d,status:r.status};
  }catch(e){
    return {ok:false,data:{error:"Network error. The server may be waking up, try again."},status:0};
  }
}

async function audit(){
  const go=$("go");
  go.disabled=true;
  $("result").hidden=true;
  say($("status"),"Working... the first request can take up to a minute while the server wakes up.","good");
  const r=await call("/api/audit",{repo:$("repo").value.trim()});
  go.disabled=false;
  if(!r.ok){
    const msg=r.status===401?"Wrong access token.":(r.data.error||"Something went wrong.");
    say($("status"),msg,"err");
    return;
  }
  const d=r.data;
  pid=d.id;
  $("status").hidden=true;
  $("sb").textContent=d.score_before;
  $("sa").textContent=d.score_after;
  $("left").textContent=d.problems_after.length?"Still missing: "+d.problems_after.join(", "):"No problems left.";
  $("draft").textContent=d.draft;
  $("done").hidden=true;
  $("ok").hidden=false;
  $("ok").disabled=false;
  $("result").hidden=false;
  $("result").scrollIntoView({behavior:"smooth"});
}

async function approve(){
  $("ok").disabled=true;
  const r=await call("/api/approve",{id:pid});
  if(!r.ok){
    $("ok").disabled=false;
    say($("done"),r.data.error||"Could not open the PR.","err");
    return;
  }
  $("ok").hidden=true;
  const box=$("done");
  box.className="msg good";
  box.textContent="PR opened: ";
  const url=String(r.data.pr_url||"");
  if(url.startsWith("https://github.com/")){
    const a=document.createElement("a");
    a.href=url;a.target="_blank";a.rel="noopener";a.textContent=url;
    box.appendChild(a);
  }
  box.hidden=false;
}
</script></body></html>"""  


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