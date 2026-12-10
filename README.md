# GitHub Insight

GitHub verisine **doğal dille soru soran** ve **SQL ile otomatik rapor üreten** bir yapay zekâ asistanı.

```
Soru (Türkçe) ──► LLM (şema bilgisiyle) ──► SQL ──► SQL Guard ──► Salt-okunur SQLite ──► Özet + Tablo
```

## Özellikler

- **/ingest** — Bir GitHub reposunun bilgilerini, issue/PR'larını ve commit'lerini SQLite'a aktarır
- **/ask** — Doğal dil sorusunu SQL'e çevirir, çalıştırır, sonucu Türkçe özetler
- **/report** — Bir soru listesinden Markdown rapor üretir
- **SQL Guard** — LLM çıktısı çalıştırılmadan önce doğrulanır: tek ifade, yalnızca `SELECT`, tablo beyaz listesi, otomatik `LIMIT`
- **Salt-okunur bağlantı** — Sorgular ikinci bir savunma hattı olarak `mode=ro` ile çalışır

## Teknoloji

Python 3.12 · FastAPI · Anthropic API · SQLite · sqlglot · httpx · Docker

## Kurulum

```bash
cp .env.example .env        # ANTHROPIC_API_KEY ve (opsiyonel) GITHUB_TOKEN ekleyin
docker compose up --build
```

veya yerelde:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Swagger arayüzü: http://localhost:8000/docs

## Kullanım

```bash
# 1) Veriyi çek
curl -X POST localhost:8000/ingest -H "Content-Type: application/json" \
  -d '{"repo": "fastapi/fastapi", "max_pages": 3}'

# 2) Soru sor
curl -X POST localhost:8000/ask -H "Content-Type: application/json" \
  -d '{"question": "En çok issue açan 5 kişi kimdir?"}'

# 3) Rapor al
curl -X POST localhost:8000/report -H "Content-Type: application/json" -d '{}'
```

## Testler

```bash
pytest -q
```

## Güvenlik notları

LLM'in ürettiği SQL'e asla doğrudan güvenilmez. Bu projede üç katman vardır:
1. Prompt'ta yalnızca `SELECT` istenir
2. `sql_guard.py` AST düzeyinde doğrular (yazma ifadeleri, çoklu ifade, bilinmeyen tablo reddedilir)
3. Veritabanı bağlantısı salt-okunur açılır

## Yol haritası

- [ ] Vektör veritabanı (Chroma/pgvector) ile commit mesajları ve issue başlıkları üzerinde semantik arama
- [ ] Few-shot örneklerle SQL doğruluğunu artırma ve değerlendirme seti
- [ ] Basit bir web arayüzü
- [ ] GitHub Actions ile CI (pytest)
- [ ] Zamanlanmış rapor üretimi

## Lisans

MIT
