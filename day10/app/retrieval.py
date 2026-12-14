"""Hybrid search combining BM25 keyword ranking and cosine vector similarity via RRF."""

import math
from collections import Counter

from app.domain import Chunk, Hit
from app.embeddings import cosine
from app.text import tokens

K1, B = (1.5, 0.75)
RRF_K = 60


def bm25_scores(query: list[str], documents: list[list[str]]) -> list[float]:
    """Score tokenized documents against query tokens using BM25."""
    if not documents:
        return []
    avg_len = sum(len(doc) for doc in documents) / len(documents) or 1.0
    doc_freq = Counter(word for doc in documents for word in set(doc))
    scores: list[float] = []
    for doc in documents:
        counts = Counter(doc)
        score = 0.0
        for word in set(query):
            freq = counts[word]
            if not freq:
                continue
            idf = math.log(
                1 + (len(documents) - doc_freq[word] + 0.5) / (doc_freq[word] + 0.5)
            )
            length_norm = 1 - B + B * len(doc) / avg_len
            score += idf * freq * (K1 + 1) / (freq + K1 * length_norm)
        scores.append(score)
    return scores


def reciprocal_rank_fusion(
    rankings: list[list[int]], k: int = RRF_K
) -> dict[int, float]:
    """Combine ranked item-index lists using position-only reciprocal rank scores."""
    fused: dict[int, float] = {}
    for ranking in rankings:
        for position, item in enumerate(ranking, start=1):
            fused[item] = fused.get(item, 0.0) + 1 / (k + position)
    return fused


def search(
    question: str,
    query_vector: list[float],
    chunks: list[Chunk],
    min_similarity: float,
    limit: int = 3,
) -> list[Hit]:
    """Return up to limit relevant chunks, or [] when the relevance gate rejects all."""
    query = tokens(question)
    if not query or not chunks:
        return []
    documents = [tokens(f"{c.doc_title} {c.section} {c.text}") for c in chunks]
    keyword = bm25_scores(query, documents)
    similar = [cosine(query_vector, c.embedding) for c in chunks]
    order = range(len(chunks))
    fused = reciprocal_rank_fusion(
        [
            sorted((i for i in order if keyword[i] > 0), key=lambda i: -keyword[i]),
            sorted(order, key=lambda i: -similar[i])[:20],
        ]
    )
    # Relevance gate: require at least 2 distinct shared query words (or all query words
    # when the query only has 1) OR vector cosine similarity >= min_similarity.
    # Anything below both thresholds is treated as unrelated so we return [] ('not found').
    needed = min(2, len(set(query)))
    hits: list[Hit] = []
    for index in sorted(fused, key=lambda i: (-fused[i], i)):
        overlap = len(set(query) & set(documents[index]))
        if overlap >= needed or similar[index] >= min_similarity:
            hits.append(Hit(chunks[index], fused[index], overlap, similar[index]))
        if len(hits) == limit:
            break
    return hits
