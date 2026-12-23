#!/usr/bin/env python3
"""Fetch the GitHub profile data used to draw the README cards.

Uses the GraphQL API through `gh auth token` (GH_TOKEN works too). Writes
`data/profile.json` with everything build_assets.py needs.
"""

from __future__ import annotations

import json
import os
import subprocess
from datetime import datetime, timezone
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "profile.json"
LOGIN = os.environ.get("PROFILE_LOGIN", "Lawyer-ray")

QUERY = """
query($login: String!) {
  user(login: $login) {
    name
    login
    bio
    createdAt
    followers { totalCount }
    following { totalCount }
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
      totalCommitContributions
      totalPullRequestContributions
    }
    repositories(first: 100, privacy: PUBLIC, ownerAffiliations: OWNER, isFork: false,
                 orderBy: { field: STARGAZERS, direction: DESC }) {
      nodes {
        name
        description
        stargazerCount
        forkCount
        primaryLanguage { name color }
        url
        pushedAt
        isFork
      }
    }
  }
}
"""


def token() -> str:
    for key in ("GH_TOKEN", "GITHUB_TOKEN"):
        if os.environ.get(key):
            return os.environ[key]
    try:
        return subprocess.check_output(["gh", "auth", "token"], text=True).strip()
    except Exception as exc:  # pragma: no cover - local convenience
        sys.exit(f"no token found: {exc}")


def fetch() -> dict:
    body = json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={"Authorization": f"bearer {token()}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=45) as resp:
        payload = json.loads(resp.read())
    if payload.get("errors"):
        sys.exit(f"GraphQL error: {payload['errors']}")
    return payload["data"]["user"]


def shape(user: dict) -> dict:
    cal = user["contributionsCollection"]["contributionCalendar"]
    days = [
        {"date": d["date"], "count": d["contributionCount"]}
        for week in cal["weeks"]
        for d in week["contributionDays"]
    ]
    repos = [r for r in user["repositories"]["nodes"] if r["name"] != LOGIN]
    stars = sum(r["stargazerCount"] for r in repos)
    forks = sum(r["forkCount"] for r in repos)

    # longest / current streak
    longest = cur = 0
    for d in days:
        if d["count"] > 0:
            cur += 1
            longest = max(longest, cur)
        else:
            cur = 0
    active = [d for d in days if d["count"] > 0]
    best = max(days, key=lambda d: d["count"]) if days else {"date": "", "count": 0}

    return {
        "login": user["login"],
        "name": user["name"] or user["login"],
        "bio": user["bio"] or "",
        "created_at": user["createdAt"],
        "followers": user["followers"]["totalCount"],
        "following": user["following"]["totalCount"],
        "contributions": cal["totalContributions"],
        "commits": user["contributionsCollection"]["totalCommitContributions"],
        "pull_requests": user["contributionsCollection"]["totalPullRequestContributions"],
        "stars": stars,
        "forks": forks,
        "longest_streak": longest,
        "active_days": len(active),
        "best_day": best,
        "days": days,
        "repositories": [
            {
                "name": r["name"],
                "description": r["description"] or "",
                "stars": r["stargazerCount"],
                "forks": r["forkCount"],
                "language": (r["primaryLanguage"] or {}).get("name") or "",
                "language_color": (r["primaryLanguage"] or {}).get("color") or "",
                "url": r["url"],
                "pushed_at": r["pushedAt"],
            }
            for r in repos
        ],
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    }


def main() -> None:
    profile = shape(fetch())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(profile, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}: {profile['contributions']} contributions, {len(profile['days'])} days")


if __name__ == "__main__":
    main()
