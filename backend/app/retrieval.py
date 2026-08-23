import math
import re
from collections import Counter
from dataclasses import dataclass
from sqlalchemy import select
from sqlalchemy.orm import Session
from .models import SourceChunk, SourceDocument

TOKEN_RE = re.compile(r"[a-zA-Z][a-zA-Z0-9'-]{2,}")
STOPWORDS = {
    "the", "and", "for", "you", "that", "with", "this", "from", "are", "was", "have", "has",
    "but", "not", "your", "what", "how", "why", "can", "all", "about", "into", "their",
    "they", "when", "then", "than", "there", "been", "will", "would", "should", "could",
}


@dataclass
class RetrievedChunk:
    title: str
    guest: str | None
    source_id: str
    chunk_index: int
    url: str | None
    content: str
    score: float


def tokenize(text: str) -> list[str]:
    return [t.lower() for t in TOKEN_RE.findall(text) if t.lower() not in STOPWORDS]


def chunk_text(text: str, max_words: int = 420, overlap: int = 70) -> list[str]:
    words = text.split()
    if not words:
        return []
    chunks: list[str] = []
    step = max(1, max_words - overlap)
    for start in range(0, len(words), step):
        chunk = " ".join(words[start:start + max_words]).strip()
        if chunk:
            chunks.append(chunk)
    return chunks


def retrieve(db: Session, query: str, limit: int = 6) -> list[RetrievedChunk]:
    query_terms = tokenize(query)
    if not query_terms:
        return []
    q_counts = Counter(query_terms)
    rows = db.execute(select(SourceChunk, SourceDocument).join(SourceDocument)).all()
    if not rows:
        return []
    doc_freq: Counter[str] = Counter()
    for chunk, _doc in rows:
        doc_freq.update(set(chunk.terms or []))
    total = len(rows)
    scored: list[RetrievedChunk] = []
    for chunk, doc in rows:
        terms = chunk.terms or tokenize(chunk.content)
        c_counts = Counter(terms)
        score = 0.0
        for term, q_weight in q_counts.items():
            if term in c_counts:
                idf = math.log((total + 1) / (1 + doc_freq[term])) + 1
                score += q_weight * c_counts[term] * idf
        if score > 0:
            scored.append(RetrievedChunk(doc.title, doc.guest, doc.source_id, chunk.chunk_index, doc.url, chunk.content, score))
    scored.sort(key=lambda item: item.score, reverse=True)
    return scored[:limit]
