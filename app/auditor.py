import json
import re
from google import genai
from google.genai import types
from pydantic import BaseModel
from app.config import get_settings
from app.retriever import DocumentChunk


class AuditFinding(BaseModel):
    verdict: str
    summary: str
    citations: list[str]


def _extract_budget_inr(text: str) -> int | None:
    match = re.search(r"Budget:\s*INR\s*([\d,]+)", text, re.IGNORECASE)
    if not match:
        return None
    return int(match.group(1).replace(",", ""))


def _extract_invoice_amount_inr(invoice_id: str, text: str) -> tuple[int | None, str | None]:
    pattern = rf"Invoice\s+{re.escape(invoice_id)}.*?Amount\s+INR\s*([\d,]+)(.*?CFO approval attached:\s*(Yes|No))?"
    match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
    if not match:
        return None, None
    amount = int(match.group(1).replace(",", ""))
    cfo_approval = match.group(3)
    return amount, cfo_approval


def _evaluate_with_gemini(question: str, chunks: list[DocumentChunk]) -> AuditFinding | None:
    settings = get_settings()
    if not settings.gemini_api_key or not chunks:
        return None

    context_block = "\n\n".join(
        f"[{chunk.chunk_id}]\n{chunk.text}" for chunk in chunks
    )
    prompt = (
        "You are AuditMesh, a strict FinOps and compliance auditor.\n"
        "Answer the audit question using ONLY the provided context chunks.\n"
        "Choose a concise uppercase verdict (such as COMPLIANT_WITHIN_BUDGET, "
        "NON_COMPLIANT_OVER_BUDGET, POLICY_REVIEW_REQUIRED, or INSUFFICIENT_EVIDENCE), "
        "write a clear factual summary, and include only relevant chunk_ids in citations.\n\n"
        f"Question: {question}\n\n"
        f"Context Chunks:\n{context_block}"
    )

    try:
        client = genai.Client(api_key=settings.gemini_api_key)
        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=AuditFinding,
                temperature=0.1,
            ),
        )
        if not response.text:
            return None
        data = json.loads(response.text)
        finding = AuditFinding.model_validate(data)
        if not finding.citations:
            finding.citations = [chunk.chunk_id for chunk in chunks]
        return finding
    except Exception:
        return None


def evaluate_audit_query(question: str, chunks: list[DocumentChunk]) -> AuditFinding:
    combined_text = "\n".join(chunk.text for chunk in chunks)
    chunk_ids = [chunk.chunk_id for chunk in chunks]

    invoice_match = re.search(r"\b(INV-\d+)\b", question, re.IGNORECASE)
    budget = _extract_budget_inr(combined_text)

    if invoice_match and budget is not None:
        invoice_id = invoice_match.group(1).upper()
        amount, cfo_approval = _extract_invoice_amount_inr(invoice_id, combined_text)
        if amount is not None:
            exceeded = amount > budget
            approval_note = (
                f"CFO approval attached: {cfo_approval}."
                if cfo_approval
                else "CFO approval status not found in retrieved context."
            )
            if exceeded:
                return AuditFinding(
                    verdict="NON_COMPLIANT_OVER_BUDGET",
                    summary=(
                        f"{invoice_id} is INR {amount:,}, which exceeds the quarterly budget of "
                        f"INR {budget:,} by INR {amount - budget:,}. {approval_note}"
                    ),
                    citations=chunk_ids,
                )
            return AuditFinding(
                verdict="COMPLIANT_WITHIN_BUDGET",
                summary=(
                    f"{invoice_id} is INR {amount:,}, which is within the quarterly budget of "
                    f"INR {budget:,}. {approval_note}"
                ),
                citations=chunk_ids,
            )

    if not chunks:
        return AuditFinding(
            verdict="INSUFFICIENT_EVIDENCE",
            summary="No relevant policy or ledger chunks were found to answer this audit question.",
            citations=[],
        )

    llm_finding = _evaluate_with_gemini(question, chunks)
    if llm_finding is not None:
        return llm_finding

    return AuditFinding(
        verdict="EVIDENCE_RETRIEVED",
        summary=f"Retrieved {len(chunks)} relevant context chunk(s) for review.",
        citations=chunk_ids,
    )
