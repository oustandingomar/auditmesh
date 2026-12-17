from pathlib import Path
import re
from pydantic import BaseModel


class DocumentChunk(BaseModel):
    chunk_id: str
    source: str
    text: str


def load_and_chunk_file(file_path: str, chunk_size: int = 260, overlap: int = 40) -> list[DocumentChunk]:
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Document not found: {file_path}")

    raw_text = path.read_text(encoding="utf-8").strip()
    if not raw_text:
        return []

    chunks: list[DocumentChunk] = []
    start = 0
    index = 0
    step = max(1, chunk_size - overlap)

    while start < len(raw_text):
        piece = raw_text[start : start + chunk_size].strip()
        if piece:
            chunks.append(
                DocumentChunk(
                    chunk_id=f"{path.stem}-chunk-{index}",
                    source=str(path),
                    text=piece,
                )
            )
            index += 1
        start += step

    return chunks


def _tokenize(text: str) -> set[str]:
    return {token.lower() for token in re.findall(r"[a-zA-Z0-9_-]+", text) if len(token) > 1}


def retrieve_chunks(query: str, chunks: list[DocumentChunk], top_k: int = 2) -> list[DocumentChunk]:
    query_tokens = _tokenize(query)
    if not query_tokens or not chunks:
        return chunks[:top_k]

    scored: list[tuple[int, int, DocumentChunk]] = []
    for idx, chunk in enumerate(chunks):
        chunk_tokens = _tokenize(chunk.text)
        score = len(query_tokens.intersection(chunk_tokens))
        scored.append((score, -idx, chunk))

    scored.sort(reverse=True)
    return [item[2] for item in scored[:top_k]]
