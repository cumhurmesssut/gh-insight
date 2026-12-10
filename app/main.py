from fastapi import FastAPI, HTTPException
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field

from . import github_ingest
from .config import settings
from .db import init_db
from .llm import question_to_sql, summarize
from .report import build_report, run_query
from .sql_guard import UnsafeSQLError, validate_sql

app = FastAPI(
    title="GitHub Insight",
    description="GitHub verisine doğal dille soru sor, SQL ve rapor al.",
    version="0.1.0",
)


@app.on_event("startup")
def _startup() -> None:
    init_db()


class IngestRequest(BaseModel):
    repo: str = Field(..., examples=["fastapi/fastapi"], pattern=r"^[\w.-]+/[\w.-]+$")
    max_pages: int = Field(3, ge=1, le=10)


class AskRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=500)


class ReportRequest(BaseModel):
    questions: list[str] | None = None


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "model": settings.llm_model}


@app.post("/ingest")
def ingest(req: IngestRequest) -> dict:
    try:
        return github_ingest.ingest_repo(req.repo, req.max_pages)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"GitHub verisi alınamadı: {e}")


@app.post("/ask")
def ask(req: AskRequest) -> dict:
    try:
        sql = question_to_sql(req.question)
        safe_sql = validate_sql(sql, settings.max_rows)
    except UnsafeSQLError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))
    rows = run_query(safe_sql)
    return {
        "question": req.question,
        "sql": safe_sql,
        "rows": rows,
        "summary": summarize(req.question, safe_sql, rows),
    }


@app.post("/report", response_class=PlainTextResponse)
def report(req: ReportRequest) -> str:
    return build_report(req.questions)
