from . import normalize

MIN_SCORE_THRESHOLD = 0.01

_STOPWORDS = {
    "how", "do", "i", "what", "is", "the", "a", "an", "for", "to",
    "my", "in", "on", "can", "which", "where", "when", "should",
    "with", "this", "that",
}


def parse_query(raw_query: str) -> list:
    tokens = normalize.tokenize(raw_query)
    return [t for t in tokens if t not in _STOPWORDS]


def retrieve(query: str, bm25, chunks: list, top_k: int = 5, filters: dict = None) -> list:
    query_tokens = parse_query(query)
    if not query_tokens:
        return []

    scores = bm25.get_scores(query_tokens)
    ranked = sorted(enumerate(scores), key=lambda x: x[1], reverse=True)

    results = []
    for idx, score in ranked:
        if score < MIN_SCORE_THRESHOLD:
            break
        chunk = chunks[idx]
        if filters:
            if "garment_type" in filters and filters["garment_type"]:
                if chunk.get("garment_type") != filters["garment_type"]:
                    continue
            if "size_range" in filters and filters["size_range"]:
                if chunk.get("size_range") != filters["size_range"]:
                    continue
            if "section" in filters and filters["section"]:
                if chunk.get("section") != filters["section"]:
                    continue
        results.append({"chunk": chunk, "score": float(score), "rank": len(results) + 1})
        if len(results) >= top_k:
            break

    return results
