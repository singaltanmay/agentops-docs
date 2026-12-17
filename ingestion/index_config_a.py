import argparse
import base64
import json
import re
import sys
from pathlib import Path
from time import perf_counter
from time import sleep
from urllib.error import HTTPError
from urllib.error import URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from openai import AzureOpenAI, RateLimitError

SEARCH_API_VERSION = "2024-07-01"
OPENAI_API_VERSION = "2024-02-01"
RETRY_AFTER_SECONDS = re.compile(r"retry after ([0-9]+) seconds", re.IGNORECASE)


def compute_pacing_delay(
    tokens_in_window: int, estimated_group_tokens: int, budget_tokens_per_minute: int, elapsed_seconds: float
) -> int:
    if tokens_in_window + estimated_group_tokens <= budget_tokens_per_minute:
        return 0
    return max(1, int(60 - elapsed_seconds) + 1)


def search_request(endpoint: str, token: str, method: str, path: str, payload: dict | None = None):
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    request = Request(
        endpoint.rstrip("/") + path,
        data=body,
        method=method,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json; charset=utf-8",
        },
    )
    try:
        with urlopen(request, timeout=120) as response:
            data = response.read().decode("utf-8").strip()
            return response.status, json.loads(data) if data else None
    except HTTPError as error:
        content = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Search {method} {path} failed with {error.code}: {content}") from None
    except URLError as error:
        raise RuntimeError(f"Search {method} {path} transport failure: {error}") from None


def build_index_schema(index_name: str, vector_dimensions: int) -> dict:
    return {
        "name": index_name,
        "fields": [
            {"name": "doc_key", "type": "Edm.String", "key": True, "filterable": True, "sortable": True},
            {"name": "chunk_id", "type": "Edm.String", "filterable": True, "sortable": True},
            {"name": "parent_doc_id", "type": "Edm.String", "filterable": True, "sortable": True},
            {"name": "title", "type": "Edm.String", "searchable": True, "retrievable": True},
            {
                "name": "section_path",
                "type": "Collection(Edm.String)",
                "searchable": True,
                "filterable": True,
            },
            {"name": "source_url", "type": "Edm.String", "filterable": True},
            {"name": "version", "type": "Edm.String", "filterable": True, "sortable": True},
            {"name": "content", "type": "Edm.String", "searchable": True, "retrievable": True},
            {"name": "has_code", "type": "Edm.Boolean", "filterable": True},
            {"name": "has_yaml", "type": "Edm.Boolean", "filterable": True},
            {"name": "token_count_estimate", "type": "Edm.Int32", "filterable": True, "sortable": True},
            {
                "name": "contentVector",
                "type": "Collection(Edm.Single)",
                "searchable": True,
                "retrievable": False,
                "dimensions": vector_dimensions,
                "vectorSearchProfile": "vprofile",
            },
        ],
        "vectorSearch": {
            "algorithms": [{"name": "halgo", "kind": "hnsw"}],
            "profiles": [{"name": "vprofile", "algorithm": "halgo"}],
        },
        "semantic": {
            "defaultConfiguration": "semantic-config",
            "configurations": [
                {
                    "name": "semantic-config",
                    "prioritizedFields": {
                        "titleField": {"fieldName": "title"},
                        "prioritizedContentFields": [{"fieldName": "content"}],
                    },
                }
            ],
        },
    }


def ensure_index(
    endpoint: str, token: str, index_name: str, vector_dimensions: int,
    *, replace_existing: bool = False,
):
    encoded = quote(index_name, safe="")
    try:
        status, _ = search_request(
            endpoint, token, "GET", f"/indexes/{encoded}?api-version={SEARCH_API_VERSION}"
        )
        if status == 200:
            if not replace_existing:
                raise ValueError("Index already exists. Use --replace-existing only after approval.")
            search_request(endpoint, token, "DELETE", f"/indexes/{encoded}?api-version={SEARCH_API_VERSION}")
    except RuntimeError as error:
        if "failed with 404" not in str(error):
            raise
    schema = build_index_schema(index_name, vector_dimensions)
    search_request(endpoint, token, "PUT", f"/indexes/{encoded}?api-version={SEARCH_API_VERSION}", schema)


def encode_doc_key(chunk_id: str) -> str:
    return base64.urlsafe_b64encode(chunk_id.encode("utf-8")).decode("ascii")


def load_chunks(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def embed_chunks(
    endpoint: str,
    deployment: str,
    chunks: list[dict],
    client_id: str | None,
    embedding_tpm_budget: int,
    vector_dimensions: int,
) -> tuple[list[dict], int]:
    with DefaultAzureCredential(managed_identity_client_id=client_id, require_envvar=True) as credential:
        token_provider = get_bearer_token_provider(credential, "https://cognitiveservices.azure.com/.default")
        with AzureOpenAI(
            azure_endpoint=endpoint,
            api_version=OPENAI_API_VERSION,
            azure_ad_token_provider=token_provider,
            timeout=30.0,
            max_retries=0,
        ) as client:
            total_prompt_tokens = 0
            embedded = []
            batch_size = 8
            window_start = perf_counter()
            tokens_in_window = 0
            for start in range(0, len(chunks), batch_size):
                group = chunks[start : start + batch_size]
                print(
                    f"Embedding batch {start // batch_size + 1}/{(len(chunks) + batch_size - 1) // batch_size}",
                    flush=True,
                )
                estimated_group_tokens = sum(int(item.get("token_count_estimate", 0)) for item in group)
                if estimated_group_tokens <= 0:
                    estimated_group_tokens = 1
                while True:
                    elapsed = perf_counter() - window_start
                    delay = compute_pacing_delay(
                        tokens_in_window, estimated_group_tokens, embedding_tpm_budget, elapsed
                    )
                    if delay <= 0:
                        break
                    print(
                        f"Pacing embeddings; sleeping {delay}s to stay under ~{embedding_tpm_budget} TPM.",
                        flush=True,
                    )
                    sleep(delay)
                    window_start = perf_counter()
                    tokens_in_window = 0
                attempts = 0
                while True:
                    attempts += 1
                    try:
                        response = client.embeddings.create(
                            model=deployment, input=[item["content"] for item in group]
                        )
                        break
                    except RateLimitError as error:
                        if attempts >= 20:
                            raise
                        message = str(error)
                        delay = 60
                        match = RETRY_AFTER_SECONDS.search(message)
                        if match is not None:
                            delay = int(match.group(1))
                        print(f"Rate limited; sleeping {delay + 1}s before retry", flush=True)
                        sleep(delay + 1)
                if response.usage is None:
                    raise ValueError("Embedding response missing usage.")
                total_prompt_tokens += response.usage.prompt_tokens
                tokens_in_window += response.usage.prompt_tokens
                vectors = {item.index: item.embedding for item in response.data}
                if len(vectors) != len(group):
                    raise ValueError("Embedding response size mismatch.")
                for index, chunk in enumerate(group):
                    vector = vectors.get(index)
                    if vector is None or len(vector) != vector_dimensions:
                        raise ValueError("Invalid embedding vector in response.")
                    embedded.append(
                        {
                            "@search.action": "upload",
                            "doc_key": encode_doc_key(chunk["chunk_id"]),
                            "chunk_id": chunk["chunk_id"],
                            "parent_doc_id": chunk["parent_doc_id"],
                            "title": chunk["title"],
                            "section_path": chunk["section_path"],
                            "source_url": chunk["source_url"],
                            "version": chunk["version"],
                            "content": chunk["content"],
                            "has_code": chunk["has_code"],
                            "has_yaml": chunk["has_yaml"],
                            "token_count_estimate": chunk["token_count_estimate"],
                            "contentVector": vector,
                        }
                    )
            return embedded, total_prompt_tokens


def upload_documents(
    endpoint: str,
    token_provider,
    index_name: str,
    documents: list[dict],
    *,
    batch_size: int = 200,
    allow_unsafe_keys: bool = True,
):
    encoded = quote(index_name, safe="")
    query = f"api-version={SEARCH_API_VERSION}"
    if allow_unsafe_keys:
        query += "&allowUnsafeKeys=true"
    offset = 0
    current_batch_size = batch_size
    while offset < len(documents):
        batch = documents[offset : offset + current_batch_size]
        print(
            f"Uploading docs {offset + 1}-{offset + len(batch)}/{len(documents)} "
            f"(batch size {current_batch_size})",
            flush=True,
        )
        response = None
        for attempt in range(1, 7):
            try:
                _, response = search_request(
                    endpoint,
                    token_provider(),
                    "POST",
                    f"/indexes/{encoded}/docs/index?{query}",
                    {"value": batch},
                )
                break
            except RuntimeError as error:
                message = str(error)
                can_split = "transport failure" in message and current_batch_size > 25
                if can_split:
                    current_batch_size = max(25, current_batch_size // 2)
                    print(
                        f"Upload transport failure; reducing batch size to {current_batch_size} and retrying.",
                        flush=True,
                    )
                    break
                if attempt == 6:
                    raise
                backoff = min(60, 2**attempt)
                print(
                    f"Upload retry {attempt}/5 after failure: {error}. Sleeping {backoff}s.",
                    flush=True,
                )
                sleep(backoff)
        else:
            raise RuntimeError("Upload retries exhausted.")
        if response is None:
            continue
        if response is None or "value" not in response:
            raise RuntimeError("Search indexing response missing results.")
        failures = [item for item in response["value"] if not item.get("status", False)]
        if failures:
            raise RuntimeError(f"Search indexing failed for {len(failures)} documents.")
        offset += len(batch)
        if current_batch_size < batch_size:
            current_batch_size = min(batch_size, current_batch_size * 2)


def index_count(endpoint: str, token: str, index_name: str) -> int:
    encoded = quote(index_name, safe="")
    _, data = search_request(
        endpoint,
        token,
        "GET",
        f"/indexes/{encoded}/docs/$count?api-version={SEARCH_API_VERSION}",
    )
    if not isinstance(data, int):
        raise RuntimeError("Search count response is not an integer.")
    return data


def main() -> int:
    parser = argparse.ArgumentParser(description="Day 9 index + embed + upload for config A.")
    parser.add_argument("--chunks", type=Path, default=Path("data/chunks/chunks-heading_800.jsonl"))
    parser.add_argument("--search-endpoint", required=True)
    parser.add_argument("--index-name", default="agentops-day09-a")
    parser.add_argument("--openai-endpoint", required=True)
    parser.add_argument("--embedding-deployment", default="text-embedding-3-small")
    parser.add_argument("--vector-dimensions", type=int, default=1536)
    parser.add_argument("--embedding-price-per-1m", type=float, default=0.022)
    parser.add_argument("--embedding-tpm-budget", type=int, default=9000)
    parser.add_argument("--client-id", default="")
    parser.add_argument("--replace-existing", action="store_true")
    parser.add_argument("--report", type=Path, default=Path("data/index-config-a-report.json"))
    args = parser.parse_args()
    start = perf_counter()
    try:
        chunks = load_chunks(args.chunks)
        if not chunks:
            raise ValueError("Chunk file is empty.")
        with DefaultAzureCredential(managed_identity_client_id=args.client_id or None) as search_credential:
            def search_token() -> str:
                return search_credential.get_token("https://search.azure.com/.default").token

            ensure_index(
                args.search_endpoint, search_token(), args.index_name, args.vector_dimensions,
                replace_existing=args.replace_existing,
            )
            embedded, prompt_tokens = embed_chunks(
                args.openai_endpoint,
                args.embedding_deployment,
                chunks,
                args.client_id or None,
                args.embedding_tpm_budget,
                args.vector_dimensions,
            )
            upload_documents(args.search_endpoint, search_token, args.index_name, embedded)
            count = index_count(args.search_endpoint, search_token(), args.index_name)
        if count != len(embedded):
            raise RuntimeError(
                f"Index document count mismatch: index has {count}, chunker produced {len(embedded)}."
            )
        report = {
            "index_name": args.index_name,
            "search_endpoint": args.search_endpoint,
            "embedding_deployment": args.embedding_deployment,
            "vector_dimensions": args.vector_dimensions,
            "chunks_in": len(chunks),
            "documents_uploaded": len(embedded),
            "index_count": count,
            "embedding_prompt_tokens": prompt_tokens,
            "embedding_cost_estimate_usd": round(prompt_tokens * args.embedding_price_per_1m / 1_000_000, 6),
            "embedding_pricing_note": (
                f"Estimate uses USD {args.embedding_price_per_1m} per 1M tokens for {args.embedding_deployment}."
            ),
            "duration_seconds": round(perf_counter() - start, 3),
        }
        args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError, RuntimeError, json.JSONDecodeError) as error:
        print(f"Config A indexing failed: {error}", file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
