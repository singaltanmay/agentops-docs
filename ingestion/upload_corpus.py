import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

from ingestion.prepare_corpus import SCOPES, build_manifest

SUBSCRIPTION = "8b2c2a42-74c5-4f5d-a76d-d8043bff2532"
ACCOUNT = "stn6427cwl3zfzo"
CONTAINER = "corpus"
STORAGE_ARGS = (
    "--subscription", SUBSCRIPTION, "--account-name", ACCOUNT, "--auth-mode", "login",
)


def az_json(*args: str):
    return json.loads(subprocess.check_output(
        ["az", *args, "-o", "json", "--only-show-errors"], text=True
    ))


def list_blobs():
    return az_json(
        "storage", "blob", "list", *STORAGE_ARGS, "--container-name", CONTAINER,
        "--include", "m",
        "--query", "[].{path:name,etag:properties.etag,bytes:properties.contentLength,metadata:metadata}",
    )


def verify_download(manifest_path: Path, download: Path, blobs: list) -> list[dict]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected = {entry["path"]: entry for entry in manifest["files"]}
    actual = [blob["path"] for blob in blobs]
    if len(actual) != len(expected) or set(actual) != set(expected):
        raise ValueError("Blob paths must exactly match the manifest, with no extras or missing files.")
    downloaded = {
        path.relative_to(download).as_posix()
        for path in download.rglob("*") if path.is_file()
    }
    if downloaded != set(expected):
        raise ValueError("Downloaded file paths must exactly match the manifest.")
    verified = []
    for blob in sorted(blobs, key=lambda item: item["path"]):
        relative = blob["path"]
        entry = expected[relative]
        content = (download / relative).read_bytes()
        if (
            blob["bytes"] != entry["bytes"]
            or len(content) != entry["bytes"]
            or hashlib.sha256(content).hexdigest() != entry["sha256"]
        ):
            raise ValueError(f"Blob content differs from the manifest: {relative}")
        if not isinstance(blob["etag"], str) or not blob["etag"]:
            raise ValueError(f"Missing Blob ETag: {relative}")
        metadata = blob["metadata"]
        if (
            metadata.get("source_commit") != manifest["commit"]
            or metadata.get("license") != manifest["license"]["spdx_id"]
            or metadata.get("attribution") != manifest["license"]["attribution"]
        ):
            raise ValueError(f"Blob provenance metadata differs from the manifest: {relative}")
        verified.append({
            "path": relative, "bytes": len(content), "sha256": entry["sha256"],
            "etag": blob["etag"],
        })
    return verified


def main() -> int:
    parser = argparse.ArgumentParser(description="Upload and hash-verify the approved Day 6 corpus.")
    parser.add_argument("--source", type=Path, default=Path("data/kubernetes-website"))
    parser.add_argument("--manifest", type=Path, default=Path("data/corpus-manifest.json"))
    parser.add_argument("--receipt", type=Path, default=Path("data/corpus-blob-receipt.json"))
    args = parser.parse_args()
    started = perf_counter()
    try:
        manifest_bytes = args.manifest.read_bytes()
        manifest = json.loads(manifest_bytes)
        if build_manifest(args.source, manifest["branch"], manifest["commit"]) != manifest:
            raise ValueError("Source inventory differs from the approved manifest.")
        if args.receipt.exists():
            raise ValueError("Receipt already exists; inspect it before attempting any new upload.")
        account = az_json("account", "show")
        if account["id"] != SUBSCRIPTION or account["state"] != "Enabled":
            raise ValueError("Active subscription differs from the approved enabled subscription.")
        container = az_json(
            "storage", "container", "show", *STORAGE_ARGS, "--name", CONTAINER,
        )
        if container["properties"]["publicAccess"] is not None:
            raise ValueError("The corpus container must remain private.")
        if list_blobs():
            raise ValueError("Initial upload requires an empty container; no overwrites are allowed.")

        receipt = {
            "status": "uploading",
            "started_at": datetime.now(timezone.utc).isoformat(),
            "subscription": SUBSCRIPTION, "account": ACCOUNT, "container": CONTAINER,
            "commit": manifest["commit"],
            "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
            "baseline_blob_count": 0,
            "planned_paths": [entry["path"] for entry in manifest["files"]],
            "blobs": [],
        }
        args.receipt.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
        for scope in SCOPES:
            az_json(
                "storage", "blob", "upload-batch", *STORAGE_ARGS,
                "--destination", CONTAINER, "--source", str(args.source / scope),
                "--destination-path", scope, "--pattern", "*.md",
                "--type", "block", "--overwrite", "false", "--validate-content",
                "--content-type", "text/markdown; charset=utf-8", "--no-progress",
                "--metadata",
                f"source_commit={manifest['commit']}",
                f"license={manifest['license']['spdx_id']}",
                f"license_url={manifest['license']['url']}",
                f"attribution={manifest['license']['attribution']}",
                f"source_repository={manifest['repository']}",
            )
        blobs = list_blobs()
        receipt["status"] = "uploaded_pending_verification"
        receipt["blobs"] = blobs
        args.receipt.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
        if {blob["path"] for blob in blobs} != set(receipt["planned_paths"]):
            raise ValueError("Uploaded Blob paths differ from the manifest; download not attempted.")
        with tempfile.TemporaryDirectory(prefix="agentops-corpus-verify-") as directory:
            az_json(
                "storage", "blob", "download-batch", *STORAGE_ARGS,
                "--source", CONTAINER, "--destination", directory,
                "--pattern", "*.md", "--overwrite", "false", "--no-progress",
            )
            verified = verify_download(args.manifest, Path(directory), blobs)
        if list_blobs() != blobs:
            raise ValueError("Blob inventory changed during verification; no verified receipt written.")
        receipt.update({
            "status": "verified",
            "verified_at": datetime.now(timezone.utc).isoformat(),
            "wall_seconds": round(perf_counter() - started, 3),
            "file_count": len(verified),
            "bytes": sum(blob["bytes"] for blob in verified),
            "blobs": verified,
        })
        args.receipt.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"Corpus upload/verification failed: {error}", file=sys.stderr)
        print("Inspect any partial receipt and Blob inventory before retrying; no cleanup was run.", file=sys.stderr)
        return 1
    print(json.dumps({key: value for key, value in receipt.items() if key not in ("blobs", "planned_paths")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
