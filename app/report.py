"""Soru listesinden otomatik Markdown raporu üretir."""
from datetime import date

from .db import get_readonly_conn
from .llm import question_to_sql, summarize
from .sql_guard import validate_sql
from .config import settings

DEFAULT_QUESTIONS = [
    "Hangi repoların en çok yıldızı var? İlk 5'i listele.",
    "Son 30 günde en çok commit atan 5 kişi kimdir?",
    "Açık ve kapalı issue sayıları nedir? (pull request'ler hariç)",
    "Issue'ların ortalama kapanma süresi kaç gün?",
]


def run_query(sql: str) -> list[dict]:
    safe_sql = validate_sql(sql, settings.max_rows)
    with get_readonly_conn() as conn:
        return [dict(r) for r in conn.execute(safe_sql).fetchall()]


def to_markdown_table(rows: list[dict]) -> str:
    if not rows:
        return "_Sonuç yok._"
    cols = list(rows[0].keys())
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in rows[:20]:
        lines.append("| " + " | ".join(str(r[c]) for c in cols) + " |")
    return "\n".join(lines)


def build_report(questions: list[str] | None = None) -> str:
    questions = questions or DEFAULT_QUESTIONS
    parts = [f"# GitHub Insight Raporu — {date.today().isoformat()}\n"]
    for q in questions:
        parts.append(f"## {q}\n")
        try:
            sql = question_to_sql(q)
            safe = validate_sql(sql, settings.max_rows)
            rows = run_query(safe)
            parts.append(summarize(q, safe, rows) + "\n")
            parts.append(f"```sql\n{safe}\n```\n")
            parts.append(to_markdown_table(rows) + "\n")
        except Exception as e:  # rapor tek soruda patlamasın
            parts.append(f"> Bu soru yanıtlanamadı: `{e}`\n")
    return "\n".join(parts)
