"""GitHub REST API'den veri çekip SQLite'a yazar."""
import httpx

from .config import settings
from .db import get_conn, init_db

API = "https://api.github.com"


def _headers() -> dict:
    h = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    if settings.github_token:
        h["Authorization"] = f"Bearer {settings.github_token}"
    return h


def _get(client: httpx.Client, path: str, params: dict | None = None) -> list | dict:
    r = client.get(f"{API}{path}", params=params, headers=_headers(), timeout=30)
    r.raise_for_status()
    return r.json()


def ingest_repo(full_name: str, max_pages: int = 3) -> dict:
    """owner/repo için repo bilgisi, issue/PR ve commit'leri çeker."""
    init_db()
    counts = {"issues": 0, "commits": 0}
    with httpx.Client() as client, get_conn() as conn:
        repo = _get(client, f"/repos/{full_name}")
        conn.execute(
            """INSERT INTO repos (id, full_name, description, language, stars, forks,
                                  open_issues, created_at, updated_at)
               VALUES (?,?,?,?,?,?,?,?,?)
               ON CONFLICT(id) DO UPDATE SET
                 description=excluded.description, language=excluded.language,
                 stars=excluded.stars, forks=excluded.forks,
                 open_issues=excluded.open_issues, updated_at=excluded.updated_at""",
            (
                repo["id"], repo["full_name"], repo.get("description"),
                repo.get("language"), repo["stargazers_count"], repo["forks_count"],
                repo["open_issues_count"], repo["created_at"], repo["updated_at"],
            ),
        )

        for page in range(1, max_pages + 1):
            issues = _get(
                client, f"/repos/{full_name}/issues",
                {"state": "all", "per_page": 100, "page": page},
            )
            if not issues:
                break
            for i in issues:
                conn.execute(
                    """INSERT OR REPLACE INTO issues
                       (id, repo_id, number, title, state, author, comments,
                        is_pull_request, created_at, closed_at)
                       VALUES (?,?,?,?,?,?,?,?,?,?)""",
                    (
                        i["id"], repo["id"], i["number"], i["title"], i["state"],
                        (i.get("user") or {}).get("login"), i.get("comments", 0),
                        1 if "pull_request" in i else 0,
                        i["created_at"], i.get("closed_at"),
                    ),
                )
                counts["issues"] += 1

        for page in range(1, max_pages + 1):
            commits = _get(
                client, f"/repos/{full_name}/commits",
                {"per_page": 100, "page": page},
            )
            if not commits:
                break
            for c in commits:
                conn.execute(
                    """INSERT OR REPLACE INTO commits
                       (sha, repo_id, author, message, committed_at)
                       VALUES (?,?,?,?,?)""",
                    (
                        c["sha"], repo["id"],
                        (c.get("author") or {}).get("login")
                        or c["commit"]["author"]["name"],
                        c["commit"]["message"].split("\n")[0],
                        c["commit"]["author"]["date"],
                    ),
                )
                counts["commits"] += 1
    return {"repo": full_name, **counts}
