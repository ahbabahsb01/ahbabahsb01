#!/usr/bin/env python3
"""Refresh the Featured Work block using public repositories owned by a GitHub user.

Configuration (environment variables):
  GITHUB_USERNAME       GitHub account to query (required)
  GITHUB_TOKEN          Optional token; GitHub Actions supplies this automatically
  FEATURED_SORT         stars | forks | updated | created (default: stars)
  FEATURED_LIMIT        Number of repositories to show (default: 4)
  FEATURED_MIN_STARS    Minimum star count (default: 0)
  FEATURED_LANGUAGES    Optional comma-separated allow-list, e.g. Rust,C++
  FEATURED_EXCLUDE      Optional comma-separated repository names to exclude
  README_PATH           README path (default: README.md)

The script intentionally excludes forks, archived repositories, disabled
repositories, and the repository hosting this profile README.
"""

from __future__ import annotations

import html
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

START = "<!-- FEATURED-WORK:START -->"
END = "<!-- FEATURED-WORK:END -->"
API = "https://api.github.com"


def fetch_repositories(username: str, token: str | None) -> list[dict[str, Any]]:
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "profile-featured-work-updater",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"

    repositories: list[dict[str, Any]] = []
    page = 1
    while True:
        query = urllib.parse.urlencode(
            {"type": "owner", "sort": "updated", "direction": "desc", "per_page": 100, "page": page}
        )
        url = f"{API}/users/{urllib.parse.quote(username)}/repos?{query}"
        request = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                batch = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"GitHub API returned HTTP {exc.code}: {detail[:500]}") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"Could not reach GitHub API: {exc}") from exc

        if not isinstance(batch, list):
            raise RuntimeError("Unexpected GitHub API response: expected a repository list")
        repositories.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return repositories


def sort_key(repo: dict[str, Any], mode: str) -> tuple[Any, ...]:
    pushed = repo.get("pushed_at") or ""
    created = repo.get("created_at") or ""
    if mode == "forks":
        return (int(repo.get("forks_count") or 0), int(repo.get("stargazers_count") or 0), pushed)
    if mode == "updated":
        return (pushed, int(repo.get("stargazers_count") or 0), int(repo.get("forks_count") or 0))
    if mode == "created":
        return (created, int(repo.get("stargazers_count") or 0), pushed)
    return (int(repo.get("stargazers_count") or 0), int(repo.get("forks_count") or 0), pushed)


def compact_description(value: str | None) -> str:
    text = re.sub(r"\s+", " ", value or "A project built with curiosity and care.").strip()
    if len(text) > 190:
        text = text[:187].rstrip() + "..."
    return html.escape(text, quote=True)


def render_cards(repositories: list[dict[str, Any]]) -> str:
    if not repositories:
        return "<p><i>No public repositories match the current Featured Work filters yet.</i></p>"

    cells: list[str] = []
    for repo in repositories:
        name = html.escape(str(repo.get("name") or "repository"), quote=True)
        url = html.escape(str(repo.get("html_url") or "#"), quote=True)
        description = compact_description(repo.get("description"))
        language = html.escape(str(repo.get("language") or "Various"), quote=True)
        stars = int(repo.get("stargazers_count") or 0)
        forks = int(repo.get("forks_count") or 0)
        pushed_raw = repo.get("pushed_at")
        try:
            pushed = datetime.fromisoformat(str(pushed_raw).replace("Z", "+00:00")).date().isoformat()
        except (TypeError, ValueError):
            pushed = "unknown"

        cells.append(
            "<td width=\"50%\" valign=\"top\">\n"
            f"  <h3><a href=\"{url}\">{name}</a></h3>\n"
            f"  <p>{description}</p>\n"
            f"  <sub><code>{language}</code> &nbsp; ⭐ {stars} &nbsp; 🍴 {forks}<br/>Updated {pushed}</sub>\n"
            "</td>"
        )

    rows: list[str] = []
    for index in range(0, len(cells), 2):
        row = cells[index:index + 2]
        if len(row) == 1:
            row.append('<td width="50%"></td>')
        rows.append("<tr>\n" + "\n".join(row) + "\n</tr>")
    return "<table>\n" + "\n".join(rows) + "\n</table>"


def main() -> int:
    username = os.environ.get("GITHUB_USERNAME", "").strip()
    if not username:
        print("ERROR: GITHUB_USERNAME is required", file=sys.stderr)
        return 2

    mode = os.environ.get("FEATURED_SORT", "stars").strip().lower()
    allowed_modes = {"stars", "forks", "updated", "created"}
    if mode not in allowed_modes:
        raise ValueError(f"FEATURED_SORT must be one of: {', '.join(sorted(allowed_modes))}")

    limit = max(1, min(12, int(os.environ.get("FEATURED_LIMIT", "4"))))
    min_stars = max(0, int(os.environ.get("FEATURED_MIN_STARS", "0")))
    languages = {item.strip().casefold() for item in os.environ.get("FEATURED_LANGUAGES", "").split(",") if item.strip()}
    exclude_names = {item.strip().casefold() for item in os.environ.get("FEATURED_EXCLUDE", "").split(",") if item.strip()}

    current_repo = os.environ.get("GITHUB_REPOSITORY", "")
    if current_repo and "/" in current_repo:
        exclude_names.add(current_repo.split("/", 1)[1].casefold())
    # A profile README repository should never appear as a featured project.
    exclude_names.add(username.casefold())

    repositories = fetch_repositories(username, os.environ.get("GITHUB_TOKEN"))
    candidates = []
    for repo in repositories:
        name = str(repo.get("name") or "")
        if not name or name.casefold() in exclude_names:
            continue
        if repo.get("fork") or repo.get("archived") or repo.get("disabled") or repo.get("private"):
            continue
        if int(repo.get("stargazers_count") or 0) < min_stars:
            continue
        language = str(repo.get("language") or "").casefold()
        if languages and language not in languages:
            continue
        candidates.append(repo)

    candidates.sort(key=lambda item: sort_key(item, mode), reverse=True)
    selected = candidates[:limit]

    readme_path = Path(os.environ.get("README_PATH", "README.md"))
    content = readme_path.read_text(encoding="utf-8")
    if content.count(START) != 1 or content.count(END) != 1:
        raise RuntimeError(f"README must contain exactly one {START} and one {END} marker")
    start = content.index(START) + len(START)
    end = content.index(END)
    if end < start:
        raise RuntimeError("Featured Work markers are in the wrong order")

    replacement = "\n\n" + render_cards(selected) + "\n\n"
    updated = content[:start] + replacement + content[end:]
    if updated != content:
        readme_path.write_text(updated, encoding="utf-8")
        print(f"Updated {readme_path} with {len(selected)} repositories (sort={mode}).")
    else:
        print("Featured Work is already up to date.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:  # make Actions logs actionable
        print(f"ERROR: {error}", file=sys.stderr)
        raise SystemExit(1)
