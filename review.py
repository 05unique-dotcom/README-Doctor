import re

README_SECTIONS = ("Architecture", "Run locally", "Configuration", "Demo", "License")

_HEADING = re.compile(r"^\s{0,3}#{1,3}\s+(.*?)\s*#*\s*$")
_URL = re.compile(r"https?://\S+", re.IGNORECASE)
_SECRET = re.compile(r"sk-ant-[A-Za-z0-9_-]{8,}")


def readme_problems(text: str) -> list:
    lines = text.splitlines()

    headings = []
    for i, line in enumerate(lines):
        m = _HEADING.match(line)
        if m:
            headings.append((i, m.group(1)))

    problems = []
    found = {}
    for section in README_SECTIONS:
        for idx, (line_no, title) in enumerate(headings):
            if title.lower().startswith(section.lower()):
                found[section] = idx
                break
        else:
            problems.append(f"missing section: {section}")

    if "Demo" in found:
        idx = found["Demo"]
        start_line = headings[idx][0] + 1
        end_line = headings[idx + 1][0] if idx + 1 < len(headings) else len(lines)
        body = "\n".join(lines[start_line:end_line])
        if not _URL.search(body):
            problems.append("demo: no link")

    if _SECRET.search(text):
        problems.append("secret-like string")

    return problems