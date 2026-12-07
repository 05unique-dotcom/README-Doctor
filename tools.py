import base64
import os
import time

import requests

GITHUB_API = "https://api.github.com"
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
MODEL = "openai/gpt-oss-120b"


def _gh():
    return {
        "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
        "Accept": "application/vnd.github+json",
    }


def fetch_readme(repo: str) -> dict:
    """Read a repo's README. repo = 'owner/name'."""
    r = requests.get(f"{GITHUB_API}/repos/{repo}/readme", headers=_gh(), timeout=30)
    r.raise_for_status()
    data = r.json()
    text = base64.b64decode(data["content"]).decode("utf-8")
    return {"path": data["path"], "sha": data["sha"], "content": text}


def propose_readme(repo: str, content: str, problems: list) -> str:
    """Ask the model for an improved README that fixes the listed problems."""
        prompt = (
        f"Improve the README of the GitHub repo {repo}. "
        f"Fix these problems: {problems}. "
        "Keep these exact section headings: Architecture, Run locally, "
        "Configuration, Demo, License. "
        "Use only facts present in the current README. Do not invent "
        "tests, versions, commands, endpoints, links or secrets. "
        "Return only the full README in Markdown.\n\n" + content
    )
    r = requests.post(
        GROQ_URL,
        headers={"Authorization": f"Bearer {os.environ['GROQ_API_KEY']}"},
        json={"model": MODEL, "messages": [{"role": "user", "content": prompt}]},
        timeout=120,
    )
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]


def open_pr(repo: str, path: str, sha: str, content: str) -> str:
    """Create a branch, commit the new README, open one PR. Returns the PR URL."""
    h = _gh()
    base = requests.get(f"{GITHUB_API}/repos/{repo}", headers=h, timeout=30)
    base.raise_for_status()
    default = base.json()["default_branch"]

    ref = requests.get(f"{GITHUB_API}/repos/{repo}/git/ref/heads/{default}", headers=h, timeout=30)
    ref.raise_for_status()
    base_sha = ref.json()["object"]["sha"]

    branch = f"readme-doctor-{int(time.time())}"
    r = requests.post(
        f"{GITHUB_API}/repos/{repo}/git/refs",
        headers=h,
        json={"ref": f"refs/heads/{branch}", "sha": base_sha},
        timeout=30,
    )
    r.raise_for_status()

    r = requests.put(
        f"{GITHUB_API}/repos/{repo}/contents/{path}",
        headers=h,
        json={
            "message": "docs: improve README (README Doctor)",
            "content": base64.b64encode(content.encode("utf-8")).decode("ascii"),
            "sha": sha,
            "branch": branch,
        },
        timeout=30,
    )
    r.raise_for_status()

    r = requests.post(
        f"{GITHUB_API}/repos/{repo}/pulls",
        headers=h,
        json={
            "title": "Improve README",
            "head": branch,
            "base": default,
            "body": "Proposed by README Doctor and approved by a human.",
        },
        timeout=30,
    )
    r.raise_for_status()
    return r.json()["html_url"]