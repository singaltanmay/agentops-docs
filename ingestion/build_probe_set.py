import argparse
import json
import re
import sys
from pathlib import Path

TARGET_COUNTS = {
    "factoid": 12,
    "how_to": 8,
    "config_yaml": 6,
    "troubleshooting": 4,
}

TROUBLE_HINT = re.compile(r"(troubleshoot|debug|failure|error|diagnos|incident|recover)", re.I)


def choose_category(chunk: dict) -> str:
    source = chunk["source_url"]
    heading = " ".join(chunk["section_path"]).lower()
    if TROUBLE_HINT.search(source) or TROUBLE_HINT.search(heading):
        return "troubleshooting"
    if chunk["has_yaml"]:
        return "config_yaml"
    if "/content/en/docs/tasks/" in source:
        return "how_to"
    return "factoid"


def make_question(category: str, heading: str, title: str) -> str:
    subject = heading or title or "this section"
    if category == "factoid":
        return f"What does the Kubernetes docs section '{subject}' explain?"
    if category == "how_to":
        return f"How does Kubernetes documentation describe the steps for '{subject}'?"
    if category == "config_yaml":
        return f"What YAML or configuration details are shown in the section '{subject}'?"
    return f"What troubleshooting guidance is given in the section '{subject}'?"


def build_probe_set(chunks_path: Path, output_path: Path, report_path: Path):
    chunks = [json.loads(line) for line in chunks_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    picked = []
    counts = {key: 0 for key in TARGET_COUNTS}
    seen_sources = set()
    for chunk in sorted(chunks, key=lambda item: (item["source_url"], item["chunk_id"])):
        category = choose_category(chunk)
        if counts[category] >= TARGET_COUNTS[category]:
            continue
        source = chunk["source_url"]
        if source in seen_sources:
            continue
        heading = chunk["section_path"][-1] if chunk["section_path"] else chunk["title"]
        if not heading or len(chunk["content"]) < 120:
            continue
        picked.append(
            {
                "id": f"probe-{len(picked)+1:03d}",
                "category": category,
                "question": make_question(category, heading, chunk["title"]),
                "source_page": source,
                "expected_chunk_id": chunk["chunk_id"],
                "expected_parent_doc_id": chunk["parent_doc_id"],
                "expected_section_path": chunk["section_path"],
            }
        )
        counts[category] += 1
        seen_sources.add(source)
        if all(counts[key] >= TARGET_COUNTS[key] for key in TARGET_COUNTS):
            break
    if len(picked) != sum(TARGET_COUNTS.values()):
        raise ValueError(f"Could not satisfy target category counts. Got {counts}.")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(json.dumps(item, ensure_ascii=False) for item in picked) + "\n", encoding="utf-8")
    report_path.write_text(
        json.dumps(
            {
                "rows": len(picked),
                "category_counts": counts,
                "output": str(output_path),
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return picked, counts


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Day 10 probe-v1 from config A chunks.")
    parser.add_argument("--chunks", type=Path, default=Path("data/chunks/chunks-heading_800.jsonl"))
    parser.add_argument("--output", type=Path, default=Path("evals/probe-v1.jsonl"))
    parser.add_argument("--report", type=Path, default=Path("evals/probe-v1-report.json"))
    args = parser.parse_args()
    try:
        _, counts = build_probe_set(args.chunks, args.output, args.report)
    except (OSError, ValueError, json.JSONDecodeError) as error:
        print(f"Probe set build failed: {error}", file=sys.stderr)
        return 1
    print(json.dumps({"rows": sum(counts.values()), "category_counts": counts}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
