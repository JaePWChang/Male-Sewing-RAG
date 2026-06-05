from .query import parse_query


def build_response(results: list, query: str) -> dict:
    matched_terms = parse_query(query)

    if not results:
        return {
            "found": False,
            "query": query,
            "matched_terms": matched_terms,
            "results": [],
            "message": (
                "No matching pattern content found for your query. "
                "Try different terms or check that relevant patterns have been ingested."
            ),
        }

    formatted = []
    for r in results:
        chunk = r["chunk"]
        source = chunk.get("source", "Unknown")
        page = chunk.get("page_number")
        section = chunk.get("section", "")
        page_str = f"p.{page}" if page else "p.?"
        citation = f"[{source}, {page_str} – {section}]"

        formatted.append({
            "rank": r["rank"],
            "score": r["score"],
            "source": source,
            "section": section,
            "page": page,
            "garment_type": chunk.get("garment_type", ""),
            "text": chunk.get("raw_text", ""),
            "citation": citation,
        })

    return {
        "found": True,
        "query": query,
        "matched_terms": matched_terms,
        "results": formatted,
        "message": f"{len(formatted)} result(s) found.",
    }
