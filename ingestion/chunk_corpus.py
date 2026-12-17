import argparse
import hashlib
import json
import math
import re
import statistics
import sys
from dataclasses import dataclass
from pathlib import Path

from ingestion.prepare_corpus import FENCE

TOKEN_RE = re.compile(r"[A-Za-z0-9_]+|[^\sA-Za-z0-9_]")


@dataclass(frozen=True)
class ChunkConfig:
    name: str
    mode: str
    target_tokens: int | None = None
    max_chars: int | None = None
    overlap_chars: int = 0


CONFIGS = [
    ChunkConfig(name="heading_800", mode="heading", target_tokens=800),
    ChunkConfig(name="heading_400", mode="heading", target_tokens=400),
    ChunkConfig(name="fixed_1000_overlap_10pct", mode="fixed", max_chars=1000, overlap_chars=100),
    ChunkConfig(name="fixed_500", mode="fixed", max_chars=500, overlap_chars=0),
]


def estimate_tokens(text: str) -> int:
    return len(TOKEN_RE.findall(text))


def has_mid_fence_cut(text: str) -> bool:
    fences = 0
    in_fence = False
    fence_marker = ""
    for line in text.splitlines():
        match = FENCE.fullmatch(line)
        if match is None:
            continue
        marker, info = match.groups()
        if in_fence:
            if marker[0] == fence_marker[0] and len(marker) >= len(fence_marker) and not info.strip():
                in_fence = False
                fence_marker = ""
                fences += 1
            continue
        if marker[0] == "`" and "`" in info:
            continue
        in_fence = True
        fence_marker = marker
        fences += 1
    return in_fence or fences % 2 == 1


def split_atomic_blocks(text: str) -> list[str]:
    lines = text.splitlines()
    blocks: list[str] = []
    current: list[str] = []
    in_fence = False
    fence_marker = ""
    for line in lines:
        match = FENCE.fullmatch(line)
        if match is not None:
            marker, info = match.groups()
            if in_fence:
                current.append(line)
                if marker[0] == fence_marker[0] and len(marker) >= len(fence_marker) and not info.strip():
                    blocks.append("\n".join(current).strip())
                    current = []
                    in_fence = False
                    fence_marker = ""
                continue
            if current:
                block = "\n".join(current).strip()
                if block:
                    blocks.append(block)
                current = []
            if not (marker[0] == "`" and "`" in info):
                in_fence = True
                fence_marker = marker
                current = [line]
                continue
        if in_fence:
            current.append(line)
            continue
        if line.strip():
            current.append(line)
        else:
            block = "\n".join(current).strip()
            if block:
                blocks.append(block)
            current = []
    block = "\n".join(current).strip()
    if block:
        blocks.append(block)
    return blocks if blocks else [text.strip()]


def chunk_heading_aware(text: str, target_tokens: int) -> list[str]:
    blocks = split_atomic_blocks(text)
    chunks: list[str] = []
    current: list[str] = []
    token_total = 0
    for block in blocks:
        block_tokens = estimate_tokens(block)
        if current and token_total + block_tokens > target_tokens:
            chunks.append("\n\n".join(current).strip())
            current = [block]
            token_total = block_tokens
            continue
        current.append(block)
        token_total += block_tokens
    if current:
        chunks.append("\n\n".join(current).strip())
    return [chunk for chunk in chunks if chunk]


def chunk_fixed(text: str, max_chars: int, overlap_chars: int) -> list[str]:
    if max_chars <= 0 or overlap_chars < 0 or overlap_chars >= max_chars:
        raise ValueError("Invalid fixed chunk configuration.")
    normalized = text.strip()
    if not normalized:
        return []
    chunks = []
    step = max_chars - overlap_chars
    for start in range(0, len(normalized), step):
        chunk = normalized[start : start + max_chars]
        if chunk:
            chunks.append(chunk)
        if start + max_chars >= len(normalized):
            break
    return chunks


def run_config(parsed_documents: list[dict], config: ChunkConfig) -> tuple[list[dict], dict]:
    chunks: list[dict] = []
    token_counts = []
    with_code = 0
    with_mid_code_cut = 0
    for document in parsed_documents:
        content = document["body"]
        if config.mode == "heading":
            parts = chunk_heading_aware(content, config.target_tokens or 800)
        else:
            parts = chunk_fixed(content, config.max_chars or 500, config.overlap_chars)
        for index, chunk_body in enumerate(parts):
            token_count = estimate_tokens(chunk_body)
            cut = has_mid_fence_cut(chunk_body)
            has_code = "```" in chunk_body or "~~~" in chunk_body
            if has_code:
                with_code += 1
            if cut:
                with_mid_code_cut += 1
            token_counts.append(token_count)
            base_id = f"{document['id']}#c{index:04d}"
            chunks.append(
                {
                    "chunk_id": base_id,
                    "parent_doc_id": document["id"],
                    "section_path": document["section_path"],
                    "title": document["title"],
                    "source_url": document["source_url"],
                    "version": document["version"],
                    "content": chunk_body,
                    "has_code": has_code,
                    "has_yaml": document["has_yaml"] and has_code,
                    "token_count_estimate": token_count,
                    "char_count": len(chunk_body),
                }
            )
    stats = {
        "config": config.name,
        "chunks": len(chunks),
        "mean_tokens_estimate": round(statistics.fmean(token_counts), 2) if token_counts else 0,
        "median_tokens_estimate": statistics.median(token_counts) if token_counts else 0,
        "pct_with_code": round((with_code * 100.0 / len(chunks)), 3) if chunks else 0,
        "pct_mid_code_cut": round((with_mid_code_cut * 100.0 / len(chunks)), 3) if chunks else 0,
        "max_tokens_estimate": max(token_counts) if token_counts else 0,
        "min_tokens_estimate": min(token_counts) if token_counts else 0,
        "token_estimator": "regex-token-count",
    }
    return chunks, stats


def run_chunk_experiment(parsed_path: Path, output_dir: Path, experiment_path: Path) -> dict:
    parsed_documents = [
        json.loads(line) for line in parsed_path.read_text(encoding="utf-8").splitlines() if line.strip()
    ]
    output_dir.mkdir(parents=True, exist_ok=True)
    results = {"parsed_documents": len(parsed_documents), "configs": [], "artifacts": {}}
    for config in CONFIGS:
        chunks, stats = run_config(parsed_documents, config)
        output_path = output_dir / f"chunks-{config.name}.jsonl"
        lines = [json.dumps(chunk, ensure_ascii=False) for chunk in chunks]
        output_path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
        artifact_hash = hashlib.sha256(output_path.read_bytes()).hexdigest()
        results["configs"].append(stats)
        results["artifacts"][config.name] = {
            "path": str(output_path),
            "sha256": artifact_hash,
            "count": len(chunks),
        }
    experiment_path.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Day 9 chunking experiment harness.")
    parser.add_argument("--parsed", type=Path, default=Path("data/parsed.jsonl"))
    parser.add_argument("--output-dir", type=Path, default=Path("data/chunks"))
    parser.add_argument("--experiment", type=Path, default=Path("data/chunk-experiment.json"))
    args = parser.parse_args()
    try:
        result = run_chunk_experiment(args.parsed, args.output_dir, args.experiment)
    except (OSError, ValueError, json.JSONDecodeError) as error:
        print(f"Chunk experiment failed: {error}", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
