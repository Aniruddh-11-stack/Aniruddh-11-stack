"""Refresh the "Recently active" section of the profile README.

Lists your most recently pushed public repositories (forks and the profile
repo itself are skipped) between the START/END markers in README.md.
Uses only the Python standard library.
"""
import json
import os
import re
import sys
import urllib.request
from datetime import datetime
from pathlib import Path

USER = os.environ.get("GH_USER", "Aniruddh-11-stack")
COUNT = int(os.environ.get("RECENT_COUNT", "5"))
README = Path(sys.argv[1] if len(sys.argv) > 1 else "README.md")
START, END = "<!--START_SECTION:recent-->", "<!--END_SECTION:recent-->"
# Repos already shown under "Selected work" (name prefixes, case-insensitive)
SKIP = [s.strip().lower() for s in os.environ.get("SKIP_REPOS", "LIDNeRF,Vision2Voice").split(",") if s.strip()]
MAX_DESC = 90


def fetch_repos():
    url = f"https://api.github.com/users/{USER}/repos?sort=pushed&per_page=30&type=owner"
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json",
                                               "User-Agent": "profile-readme-updater"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def render(repos):
    lines = []
    for r in repos:
        name = r["name"].lower()
        if r["fork"] or name == USER.lower() or any(name.startswith(s) for s in SKIP):
            continue
        pushed = datetime.strptime(r["pushed_at"], "%Y-%m-%dT%H:%M:%SZ").strftime("%b %Y")
        desc = (r.get("description") or "").strip()
        if len(desc) > MAX_DESC:
            desc = desc[:MAX_DESC].rsplit(" ", 1)[0].rstrip(".,;: ") + "…"
        lang = r.get("language")
        line = f"- [{r['name']}]({r['html_url']})"
        if desc:
            line += f": {desc}"
        meta = " · ".join(x for x in (lang, f"updated {pushed}") if x)
        lines.append(f"{line} <sub>{meta}</sub>")
        if len(lines) == COUNT:
            break
    return "\n".join(lines) or "- Nothing public yet."


def main():
    text = README.read_text(encoding="utf-8")
    pattern = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)
    if not pattern.search(text):
        sys.exit(f"Markers not found in {README}")
    new = pattern.sub(lambda _: f"{START}\n{render(fetch_repos())}\n{END}", text)
    if new != text:
        README.write_text(new, encoding="utf-8")
        print("README updated")
    else:
        print("No changes")


if __name__ == "__main__":
    main()
