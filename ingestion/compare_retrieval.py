import argparse
import json
import statistics
import sys
from pathlib import Path
from time import perf_counter

from app.retrieval import SEARCH_MODES, build_search_payload
from ingestion.score_recall import embed_queries, load_jsonl, search_request

def validate_probe_targets(probes: list[dict], chunks_path: Path) -> None:
    chunks = load_jsonl(chunks_path)
    chunk_ids = {chunk["chunk_id"] for chunk in chunks}
    for probe in probes:
        expected = probe["expected_chunk_id"]
        acceptable = [expected, *probe.get("acceptable_chunk_ids", [])]
        missing = [chunk_id for chunk_id in acceptable if chunk_id not in chunk_ids]
        if missing:
            raise ValueError(f"{probe['id']} references missing chunk IDs: {missing}")


def score_results(probe: dict, values: list[dict], *, top: int = 10) -> dict:
    top_values = values[:top]
    top_ids = [item.get("chunk_id") for item in top_values]
    expected_ids = [probe["expected_chunk_id"], *probe.get("acceptable_chunk_ids", [])]
    hit = any(chunk_id in expected_ids for chunk_id in top_ids)
    if not hit:
        hit = any(
            item.get("parent_doc_id") == probe["expected_parent_doc_id"]
            and item.get("section_path") == probe["expected_section_path"]
            for item in top_values
        )
    return {
        "hit_at_10": hit,
        "expected_chunk_ids": expected_ids,
        "top_chunk_ids": top_ids,
    }


def summarize_mode(rows: list[dict]) -> dict:
    if not rows:
        raise ValueError("Cannot summarize an empty retrieval run.")
    category_rows: dict[str, list[dict]] = {}
    for row in rows:
        category_rows.setdefault(row["category"], []).append(row)

    def recall(items: list[dict]) -> float:
        return round(sum(int(item["hit_at_10"]) for item in items) / len(items), 4)

    return {
        "rows": len(rows),
        "recall_at_10": recall(rows),
        "p50_latency_ms": round(statistics.median(row["latency_ms"] for row in rows), 2),
        "by_category": {
            category: {
                "rows": len(items),
                "recall_at_10": recall(items),
            }
            for category, items in sorted(category_rows.items())
        },
    }


def compare_modes(
    probes: list[dict],
    vectors: list[list[float]],
    search_endpoint: str,
    search_token: str,
    index: str,
    modes: list[str],
    *,
    top: int = 10,
    semantic_configuration: str = "semantic-config",
) -> tuple[dict, list[dict]]:
    if not probes:
        raise ValueError("Probe set is empty.")
    if len(probes) != len(vectors):
        raise ValueError("Probe and query-vector counts do not match.")
    if not modes or any(mode not in SEARCH_MODES for mode in modes):
        raise ValueError("At least one supported retrieval mode is required.")

    details = []
    summary = {}
    for mode in modes:
        mode_rows = []
        for probe, vector in zip(probes, vectors):
            payload = build_search_payload(
                mode,
                probe["question"],
                vector,
                top=top,
                semantic_configuration=semantic_configuration,
            )
            start = perf_counter()
            result = search_request(search_endpoint, search_token, index, payload)
            latency_ms = (perf_counter() - start) * 1000
            values = result.get("value", [])
            scored = score_results(probe, values, top=top)
            row = {
                "id": probe["id"],
                "category": probe["category"],
                "mode": mode,
                **scored,
                "latency_ms": round(latency_ms, 2),
            }
            mode_rows.append(row)
            details.append(row)
        summary[mode] = summarize_mode(mode_rows)
    return summary, details


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Compare vector, BM25, hybrid, and semantic retrieval modes."
    )
    parser.add_argument("--probe", type=Path, default=Path("evals/probe-v2.jsonl"))
    parser.add_argument("--chunks", type=Path, default=Path("data/chunks/chunks-heading_800.jsonl"))
    parser.add_argument("--search-endpoint", required=True)
    parser.add_argument("--index-name", required=True)
    parser.add_argument("--openai-endpoint", required=True)
    parser.add_argument("--embedding-deployment", default="text-embedding-3-small")
    parser.add_argument("--vector-dimensions", type=int, default=1536)
    parser.add_argument("--client-id", default="")
    parser.add_argument("--modes", nargs="+", choices=SEARCH_MODES, default=list(SEARCH_MODES[:3]))
    parser.add_argument("--semantic-configuration", default="semantic-config")
    parser.add_argument("--summary", type=Path, default=Path("evals/retrieval-comparison.json"))
    parser.add_argument("--details", type=Path, default=Path("evals/retrieval-details.jsonl"))
    args = parser.parse_args()
    try:
        probes = load_jsonl(args.probe)
        validate_probe_targets(probes, args.chunks)
        vectors = embed_queries(
            args.openai_endpoint,
            args.embedding_deployment,
            [item["question"] for item in probes],
            args.client_id or None,
            args.vector_dimensions,
        )
        from azure.identity import DefaultAzureCredential

        with DefaultAzureCredential() as credential:
            search_token = credential.get_token("https://search.azure.com/.default").token
        summary, details = compare_modes(
            probes,
            vectors,
            args.search_endpoint,
            search_token,
            args.index_name,
            args.modes,
            semantic_configuration=args.semantic_configuration,
        )
        args.summary.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        args.details.write_text(
            "\n".join(json.dumps(item) for item in details) + "\n", encoding="utf-8"
        )
    except (OSError, KeyError, ValueError, RuntimeError, json.JSONDecodeError) as error:
        print(f"Retrieval comparison failed: {error}", file=sys.stderr)
        return 1
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
