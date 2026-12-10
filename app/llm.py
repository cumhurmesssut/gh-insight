"""Doğal dil -> SQL ve sonuç özetleme (Anthropic API)."""
import re

import anthropic

from .config import settings
from .db import SCHEMA

SQL_SYSTEM = f"""Sen bir SQLite uzmanısın. Kullanıcının sorusunu aşağıdaki şemaya göre
TEK bir SELECT sorgusuna çevir. Yalnızca SQL döndür; açıklama, markdown veya ek metin ekleme.
Sadece SELECT kullan. Tarihler ISO-8601 metindir (strftime/date fonksiyonlarını kullan).

Şema:
{SCHEMA}
"""

SUMMARY_SYSTEM = (
    "Sen bir veri analistisin. Sana bir soru, çalıştırılan SQL ve sonuç satırları verilecek. "
    "Sonucu Türkçe, kısa ve net şekilde (en fazla 5 cümle) özetle. "
    "Sonuçta olmayan bir şeyi uydurma."
)


def _client() -> anthropic.Anthropic:
    if not settings.anthropic_api_key:
        raise RuntimeError("ANTHROPIC_API_KEY ayarlanmamış (.env dosyasına ekleyin).")
    return anthropic.Anthropic(api_key=settings.anthropic_api_key)


def _strip_fences(text: str) -> str:
    m = re.search(r"```(?:sql)?\s*(.*?)```", text, re.DOTALL | re.IGNORECASE)
    return (m.group(1) if m else text).strip()


def question_to_sql(question: str) -> str:
    if settings.mock_llm:
        return _mock_sql(question)

    resp = _client().messages.create(
        model=settings.llm_model,
        max_tokens=500,
        system=SQL_SYSTEM,
        messages=[{"role": "user", "content": question}],
    )
    return _strip_fences(resp.content[0].text)

def _mock_sql(question: str) -> str:
    q = question.lower()
    if "yıldız" in q:
        return (
            "SELECT full_name, stars FROM repos "
            "ORDER BY stars DESC LIMIT 5"
        )
    if "commit" in q:
        return (
            "SELECT author, COUNT(*) AS commits FROM commits "
            "WHERE committed_at >= date('now', '-30 days') "
            "GROUP BY author ORDER BY commits DESC LIMIT 5"
        )
    if "kapanma" in q:
        return (
            "SELECT ROUND(AVG(julianday(closed_at) - julianday(created_at)), 2) "
            "AS avg_days FROM issues "
            "WHERE state = 'closed' AND is_pull_request = 0 "
            "AND closed_at IS NOT NULL"
        )
    if "issue" in q:
        return (
            "SELECT state, COUNT(*) AS n FROM issues "
            "WHERE is_pull_request = 0 GROUP BY state"
        )
    return "SELECT 1 AS ok"

def summarize(question: str, sql: str, rows: list[dict]) -> str:
    if settings.mock_llm:
        return f"(MOCK) Bu soru için {len(rows)} satır döndü."
    preview = rows[:30]
    resp = _client().messages.create(
        model=settings.llm_model,
        max_tokens=400,
        system=SUMMARY_SYSTEM,
        messages=[{
            "role": "user",
            "content": f"Soru: {question}\nSQL: {sql}\nSatır sayısı: {len(rows)}\nÖrnek satırlar: {preview}",
        }],
    )
    return resp.content[0].text.strip()
