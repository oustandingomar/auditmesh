from pydantic import BaseModel, Field


class AuditQueryRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=2000)
    document_id: str | None = Field(default=None, max_length=120)


class AuditQueryResponse(BaseModel):
    request_id: str
    question: str
    status: str
    verdict: str = "PENDING"
    answer: str
    retrieved_chunks: list[str] = Field(default_factory=list)
