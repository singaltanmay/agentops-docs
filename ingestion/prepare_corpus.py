import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

REPOSITORY = "https://github.com/kubernetes/website.git"
SCOPES = ("content/en/docs/concepts", "content/en/docs/tasks")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")


def git_output(source: Path, *args: str) -> str:
    return subprocess.check_output(
        ["git", "-C", str(source), *args], text=True, encoding="utf-8"
    ).strip()


def fence_features(text: str) -> tuple[bool, bool]:
    has_code = False
    has_yaml = False
    delimiter = ""
    for line in text.splitlines():
        match = FENCE.fullmatch(line)
        if match is None:
            continue
        marker, info = match.groups()
        if delimiter:
            if marker[0] == delimiter[0] and len(marker) >= len(delimiter) and not info.strip():
                delimiter = ""
            continue
        if marker[0] == "`" and "`" in info:
            continue
        delimiter = marker
        has_code = True
        language = info.strip().split(maxsplit=1)
        if language and language[0].lower() in ("yaml", "yml"):
            has_yaml = True
    return has_code, has_yaml


def build_manifest(source: Path, branch: str, commit: str) -> dict[str, object]:
    source = source.resolve()
    if not re.fullmatch(r"release-\d+\.\d+", branch):
        raise ValueError("Use a Kubernetes release branch such as release-1.36.")
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("Use the full 40-character lowercase commit SHA.")
    if Path(git_output(source, "rev-parse", "--show-toplevel")).resolve() != source:
        raise ValueError("Source must be the root of the upstream checkout.")
    if git_output(source, "remote", "get-url", "origin") != REPOSITORY:
        raise ValueError("Source origin must be the Kubernetes website repository.")
    if (
        git_output(source, "rev-parse", "HEAD") != commit
        or git_output(source, "rev-parse", f"refs/heads/{branch}") != commit
    ):
        raise ValueError("Checkout HEAD and release branch must match the pinned commit.")
    if git_output(source, "status", "--porcelain", "--untracked-files=all"):
        raise ValueError("Source checkout must be clean, including untracked files.")

    license_path = source / "LICENSE"
    license_bytes = license_path.read_bytes()
    if not license_bytes.startswith(b"Attribution 4.0 International"):
        raise ValueError("Upstream license changed; review it before preparing the corpus.")

    tracked = {
        path
        for path in git_output(source, "ls-tree", "-r", "--name-only", "HEAD", "--", *SCOPES).splitlines()
        if path.endswith(".md")
    }
    local = {
        path.relative_to(source).as_posix()
        for scope in SCOPES
        for path in (source / scope).rglob("*.md")
    }
    if not tracked or tracked != local:
        raise ValueError("Local scoped Markdown paths must exactly match the pinned Git tree.")

    files = []
    scope_counts = {scope: 0 for scope in SCOPES}
    for relative in sorted(local):
        path = source / relative
        if path.is_symlink() or any(parent.is_symlink() for parent in path.parents):
            raise ValueError(f"Corpus paths must not be symlinks: {relative}")
        content = path.read_bytes()
        has_code, has_yaml = fence_features(content.decode("utf-8"))
        files.append({
            "path": relative,
            "bytes": len(content),
            "sha256": hashlib.sha256(content).hexdigest(),
            "has_code_fence": has_code,
            "has_yaml_fence": has_yaml,
        })
        for scope in SCOPES:
            if relative.startswith(scope + "/"):
                scope_counts[scope] += 1
    if not all(scope_counts.values()):
        raise ValueError("Both Concepts and Tasks must contain Markdown files.")

    return {
        "schema_version": 1,
        "repository": REPOSITORY,
        "branch": branch,
        "commit": commit,
        "scope": list(SCOPES),
        "license": {
            "spdx_id": "CC-BY-4.0",
            "url": "https://creativecommons.org/licenses/by/4.0/",
            "source": f"https://github.com/kubernetes/website/blob/{commit}/LICENSE",
            "sha256": hashlib.sha256(license_bytes).hexdigest(),
            "attribution": "The Kubernetes Authors",
        },
        "counts": {
            "markdown_files": len(files),
            "files_with_code_fences": sum(item["has_code_fence"] for item in files),
            "files_with_yaml_fences": sum(item["has_yaml_fence"] for item in files),
            "bytes": sum(item["bytes"] for item in files),
            "by_scope": scope_counts,
        },
        "files": files,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Inventory a clean, pinned Kubernetes docs corpus.")
    parser.add_argument("--source", type=Path, default=Path("data/kubernetes-website"))
    parser.add_argument("--branch", required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--output", type=Path, default=Path("data/corpus-manifest.json"))
    args = parser.parse_args()
    try:
        manifest = build_manifest(args.source, args.branch, args.commit)
        args.output.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    except (OSError, UnicodeError, ValueError, subprocess.CalledProcessError) as error:
        print(f"Corpus preparation failed: {error}", file=sys.stderr)
        return 1
    print(json.dumps({
        "manifest": str(args.output), "commit": manifest["commit"], "counts": manifest["counts"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
