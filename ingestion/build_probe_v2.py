import argparse
import json
import sys
from pathlib import Path

from ingestion.score_recall import load_jsonl

EXPECTED_CATEGORY_COUNTS = {
    "factoid": 24,
    "how_to": 16,
    "config_yaml": 12,
    "troubleshooting": 8,
}
PROBE_V1_QUESTION_REWRITES = {
    "probe-027": "What prerequisites are listed for configuring access to multiple Kubernetes clusters?",
    "probe-030": "What prerequisites are listed before creating an external load balancer?",
}


def build_probe_v2(
    probe_v1: list[dict],
    additions: list[dict],
    parsed_documents: list[dict],
    chunks: list[dict],
) -> list[dict]:
    if len(probe_v1) != 30 or len(additions) != 30:
        raise ValueError("Probe-v2 must combine 30 existing and 30 new questions.")
    parsed_by_id = {document["id"]: document for document in parsed_documents}
    chunk_ids = {chunk["chunk_id"] for chunk in chunks}

    probes = []
    for existing in probe_v1:
        expected = [existing["expected_chunk_id"], *existing.get("acceptable_chunk_ids", [])]
        missing = [chunk_id for chunk_id in expected if chunk_id not in chunk_ids]
        if missing:
            raise ValueError(f"{existing['id']} references missing chunk IDs: {missing}")
        probe = dict(existing)
        if probe["id"] in PROBE_V1_QUESTION_REWRITES:
            probe["question"] = PROBE_V1_QUESTION_REWRITES[probe["id"]]
            probe["source_origin"] = "probe_v1_rephrased"
        probes.append(probe)
    for addition in additions:
        parent_id = addition["parent_doc_id"]
        document = parsed_by_id.get(parent_id)
        if document is None:
            raise ValueError(f"{addition['id']} references an unknown parsed section: {parent_id}")
        chunk_id = f"{parent_id}#c0000"
        if chunk_id not in chunk_ids:
            raise ValueError(f"{addition['id']} references a missing chunk: {chunk_id}")
        origin = addition["source_origin"]
        if origin not in ("docs_derived", "issue_title"):
            raise ValueError(f"{addition['id']} has unsupported source origin: {origin}")
        if origin == "issue_title" and not addition.get("source_issue_url", "").startswith(
            "https://github.com/kubernetes/kubernetes/issues/"
        ):
            raise ValueError(f"{addition['id']} is missing its public source issue URL.")
        if origin == "issue_title" and not addition.get("source_phrase", "").strip():
            raise ValueError(f"{addition['id']} is missing its source issue title.")

        probe = {
            "id": addition["id"],
            "category": addition["category"],
            "question": addition["question"],
            "source_page": document["source_url"],
            "expected_chunk_id": chunk_id,
            "expected_parent_doc_id": parent_id,
            "expected_section_path": document["section_path"],
            "source_origin": origin,
        }
        for field in ("source_issue_url", "source_phrase"):
            if field in addition:
                probe[field] = addition[field]
        probes.append(probe)

    ids = [probe["id"] for probe in probes]
    if len(set(ids)) != 60:
        raise ValueError("Probe-v2 IDs must be unique.")
    questions = [probe["question"] for probe in probes]
    if any(not question.strip() for question in questions) or len(set(questions)) != 60:
        raise ValueError("Probe-v2 questions must be nonempty and unique.")
    counts = {category: sum(probe["category"] == category for probe in probes) for category in EXPECTED_CATEGORY_COUNTS}
    if counts != EXPECTED_CATEGORY_COUNTS:
        raise ValueError(f"Probe-v2 category distribution is invalid: {counts}")
    issue_sourced = sum(probe.get("source_origin") == "issue_title" for probe in probes)
    if issue_sourced < 15:
        raise ValueError("At least 15 questions must be sourced from real issue phrasing.")
    return probes


def main() -> int:
    parser = argparse.ArgumentParser(description="Build and validate the 60-row probe-v2 set.")
    parser.add_argument("--probe-v1", type=Path, default=Path("evals/probe-v1.jsonl"))
    parser.add_argument("--additions", type=Path, default=Path("evals/probe-v2-additions.jsonl"))
    parser.add_argument("--parsed", type=Path, default=Path("data/parsed.jsonl"))
    parser.add_argument("--chunks", type=Path, default=Path("data/chunks/chunks-heading_800.jsonl"))
    parser.add_argument("--output", type=Path, default=Path("evals/probe-v2.jsonl"))
    args = parser.parse_args()
    try:
        probes = build_probe_v2(
            load_jsonl(args.probe_v1),
            load_jsonl(args.additions),
            load_jsonl(args.parsed),
            load_jsonl(args.chunks),
        )
        args.output.write_text(
            "\n".join(json.dumps(probe, ensure_ascii=False) for probe in probes) + "\n",
            encoding="utf-8",
        )
    except (OSError, KeyError, ValueError, json.JSONDecodeError) as error:
        print(f"Probe-v2 build failed: {error}", file=sys.stderr)
        return 1
    print(json.dumps({"rows": len(probes), "output": str(args.output)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
