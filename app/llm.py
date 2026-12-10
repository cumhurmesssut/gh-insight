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
    resp = _client().messages.create(
        model=settings.llm_model,
        max_tokens=500,
        system=SQL_SYSTEM,
        messages=[{"role": "user", "content": question}],
    )
    return _strip_fences(resp.content[0].text)


def summarize(question: str, sql: str, rows: list[dict]) -> str:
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
