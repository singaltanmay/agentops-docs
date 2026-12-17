SEARCH_MODES = ("vector", "bm25", "hybrid", "semantic")


def build_search_payload(
    mode: str,
    question: str,
    vector: list[float],
    *,
    top: int = 10,
    semantic_configuration: str = "semantic-config",
) -> dict:
    if mode not in SEARCH_MODES:
        raise ValueError(f"Unsupported retrieval mode: {mode}")
    if not 1 <= top <= 50:
        raise ValueError("top must be between 1 and 50.")
    payload = {
        "count": False,
        "top": top,
        "select": "chunk_id,parent_doc_id,section_path",
    }
    if mode in ("bm25", "hybrid", "semantic"):
        payload["search"] = question
        payload["searchFields"] = "content,title"
    if mode in ("vector", "hybrid", "semantic"):
        payload["vectorQueries"] = [{
            "kind": "vector", "fields": "contentVector",
            "k": max(50, top) if mode == "semantic" else top, "vector": vector,
        }]
    if mode == "semantic":
        payload["queryType"] = "semantic"
        payload["semanticConfiguration"] = semantic_configuration
        payload["semanticErrorHandling"] = "fail"
    return payload
