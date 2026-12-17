import uuid
from fastapi import FastAPI, HTTPException, Request
from app.auditor import evaluate_audit_query
from app.config import get_settings
from app.retriever import load_and_chunk_file, retrieve_chunks
from app.schemas import AuditQueryRequest, AuditQueryResponse

settings = get_settings()
DOC_PATH = "data/sample_audit_doc.txt"

app = FastAPI(title=settings.app_name)


@app.middleware("http")
async def add_request_id(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response


@app.get("/health")
def health_check(request: Request):
    return {
        "status": "healthy",
        "service": settings.app_name,
        "environment": settings.app_env,
        "request_id": request.state.request_id,
    }


@app.post("/audit/query", response_model=AuditQueryResponse)
def audit_query(payload: AuditQueryRequest, request: Request) -> AuditQueryResponse:
    try:
        chunks = load_and_chunk_file(DOC_PATH)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    hits = retrieve_chunks(payload.question, chunks, top_k=3)
    finding = evaluate_audit_query(payload.question, hits)

    return AuditQueryResponse(
        request_id=request.state.request_id,
        question=payload.question,
        status="evaluated",
        verdict=finding.verdict,
        answer=finding.summary,
        retrieved_chunks=finding.citations,
    )
