import re
import uuid

import tools
from review import readme_problems

PENDING = {}
_REPO = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")


def score(problems: list) -> int:
    return max(0, 100 - 20 * len(problems))


def audit(repo: str) -> dict:
    if not _REPO.match(repo):
        raise ValueError("repo must look like owner/name")
    readme = tools.fetch_readme(repo)
    before = readme_problems(readme["content"])
    draft = tools.propose_readme(repo, readme["content"], before)
    after = readme_problems(draft)
    pid = uuid.uuid4().hex
    PENDING[pid] = {
        "repo": repo,
        "path": readme["path"],
        "sha": readme["sha"],
        "draft": draft,
    }
    return {
        "id": pid,
        "repo": repo,
        "score_before": score(before),
        "score_after": score(after),
        "problems_before": before,
        "problems_after": after,
        "draft": draft,
    }


def approve(pid: str) -> str:
    item = PENDING.pop(pid, None)
    if item is None:
        raise KeyError("unknown or already used id")
    return tools.open_pr(item["repo"], item["path"], item["sha"], item["draft"])