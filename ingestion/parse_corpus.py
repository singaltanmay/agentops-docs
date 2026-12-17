import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from ingestion.prepare_corpus import FENCE, SCOPES, build_manifest, fence_features

ATX_HEADING = re.compile(r"^ {0,3}(#{1,6})[ \t]+(.+?)[ \t]*#*[ \t]*$")
FRONT_MATTER_DELIMITER = re.compile(r"^---[ \t]*$")
FRONT_MATTER_FIELD = re.compile(r"^([A-Za-z0-9_-]+)[ \t]*:[ \t]*(.*)$")
OUTPUT_FIELDS = (
    "id",
    "title",
    "section_path",
    "source_url",
    "version",
    "body",
    "has_code",
    "has_yaml",
)


class ParsedDocument(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    title: str
    section_path: list[str]
    source_url: str
    version: str
    body: str
    has_code: bool
    has_yaml: bool


@dataclass(frozen=True)
class Section:
    heading: str | None
    path: tuple[str, ...]
    body: str


@dataclass
class ParseStats:
    pages_in: int = 0
    documents_out: int = 0
    skipped: list[dict[str, str]] | None = None
    empty_bodies: int = 0
    hand_trace_candidates: list[str] | None = None

    def __post_init__(self):
        if self.skipped is None:
            self.skipped = []
        if self.hand_trace_candidates is None:
            self.hand_trace_candidates = []


def parse_front_matter(lines: list[str]) -> tuple[dict[str, str], list[str]]:
    if not lines or FRONT_MATTER_DELIMITER.fullmatch(lines[0]) is None:
        return {}, lines
    for index in range(1, len(lines)):
        if FRONT_MATTER_DELIMITER.fullmatch(lines[index]):
            metadata = {}
            for line in lines[1:index]:
                match = FRONT_MATTER_FIELD.fullmatch(line)
                if match is None:
                    continue
                key, value = match.groups()
                metadata[key.strip().lower()] = value.strip().strip("\"'")
            return metadata, lines[index + 1:]
    return {}, lines


def split_sections(markdown: str) -> list[Section]:
    lines = markdown.splitlines()
    metadata, content = parse_front_matter(lines)
    if not content:
        return [Section(heading=metadata.get("title"), path=tuple(), body="")]

    sections: list[Section] = []
    stack: list[tuple[int, str]] = []
    buffer: list[str] = []
    current_heading: str | None = None
    in_fence = False
    fence_marker = ""

    def flush():
        nonlocal buffer, current_heading
        body = "\n".join(buffer).strip()
        sections.append(Section(current_heading, tuple(item[1] for item in stack), body))
        buffer = []

    for line in content:
        fence = FENCE.fullmatch(line)
        if fence is not None:
            marker, info = fence.groups()
            if in_fence:
                if marker[0] == fence_marker[0] and len(marker) >= len(fence_marker) and not info.strip():
                    in_fence = False
                    fence_marker = ""
            else:
                if not (marker[0] == "`" and "`" in info):
                    in_fence = True
                    fence_marker = marker
        heading = None if in_fence else ATX_HEADING.fullmatch(line)
        if heading is None:
            buffer.append(line)
            continue
        if current_heading is not None or sections:
            flush()
        level = len(heading.group(1))
        text = heading.group(2).strip()
        while stack and stack[-1][0] >= level:
            stack.pop()
        stack.append((level, text))
        current_heading = text
        buffer = [line]

    flush()
    if sections and not sections[0].body.strip():
        sections.pop(0)
    if not sections:
        sections = [Section(heading=metadata.get("title"), path=tuple(), body="")]
    return sections


def page_title(path: str, sections: list[Section]) -> str:
    for section in sections:
        if section.heading:
            return section.heading
    stem = Path(path).stem
    return " ".join(stem.split("-")) or "_index"


def parse_manifest_corpus(
    source_root: Path, manifest_path: Path, output_jsonl: Path, report_path: Path
) -> ParseStats:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    try:
        rebuilt = build_manifest(source_root, manifest["branch"], manifest["commit"])
    except ValueError as error:
        raise ValueError(f"Pinned source and manifest differ: {error}") from error
    if rebuilt != manifest:
        raise ValueError("Pinned source and manifest differ; regenerate or restore before parsing.")

    output_jsonl.parent.mkdir(parents=True, exist_ok=True)
    output_handle = output_jsonl.open("w", encoding="utf-8")
    stats = ParseStats()
    version = manifest["branch"]
    commit = manifest["commit"]
    known_paths = {entry["path"] for entry in manifest["files"]}

    with output_handle as out:
        for path in sorted(known_paths):
            if not any(path.startswith(scope + "/") for scope in SCOPES):
                stats.skipped.append({"path": path, "reason": "outside_scope"})
                continue
            absolute = source_root / path
            if not absolute.exists() or not absolute.is_file():
                stats.skipped.append({"path": path, "reason": "missing_file"})
                continue
            stats.pages_in += 1
            text = absolute.read_text(encoding="utf-8")
            sections = split_sections(text)
            title = page_title(path, sections)
            if len(stats.hand_trace_candidates) < 3:
                stats.hand_trace_candidates.append(path)
            for section_index, section in enumerate(sections):
                has_code, has_yaml = fence_features(section.body)
                document = ParsedDocument(
                    id=f"{path}#s{section_index:04d}",
                    title=title,
                    section_path=list(section.path),
                    source_url=f"https://github.com/kubernetes/website/blob/{commit}/{path}",
                    version=version,
                    body=section.body,
                    has_code=has_code,
                    has_yaml=has_yaml,
                )
                if not document.body.strip():
                    stats.empty_bodies += 1
                out.write(json.dumps(document.model_dump(), ensure_ascii=False) + "\n")
                stats.documents_out += 1

    report = {
        "schema_fields": list(OUTPUT_FIELDS),
        "manifest_path": str(manifest_path),
        "parsed_path": str(output_jsonl),
        "version": version,
        "commit": commit,
        "pages_in": stats.pages_in,
        "documents_out": stats.documents_out,
        "skipped": stats.skipped,
        "empty_bodies": stats.empty_bodies,
        "hand_trace_candidates": stats.hand_trace_candidates,
    }
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return stats


def main() -> int:
    parser = argparse.ArgumentParser(description="Day 8 heading-aware corpus parser.")
    parser.add_argument("--source", type=Path, default=Path("data/kubernetes-website"))
    parser.add_argument("--manifest", type=Path, default=Path("data/corpus-manifest.json"))
    parser.add_argument("--output", type=Path, default=Path("data/parsed.jsonl"))
    parser.add_argument("--report", type=Path, default=Path("data/parsed-report.json"))
    args = parser.parse_args()
    try:
        stats = parse_manifest_corpus(args.source, args.manifest, args.output, args.report)
    except (OSError, UnicodeError, ValueError, json.JSONDecodeError) as error:
        print(f"Corpus parsing failed: {error}", file=sys.stderr)
        return 1
    print(
        json.dumps(
            {
                "pages_in": stats.pages_in,
                "documents_out": stats.documents_out,
                "skipped": stats.skipped,
                "empty_bodies": stats.empty_bodies,
                "output": str(args.output),
                "report": str(args.report),
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
