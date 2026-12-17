import argparse
import json
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from openai import AzureOpenAI

SEARCH_API_VERSION = "2024-07-01"
OPENAI_API_VERSION = "2024-02-01"


def search_request(endpoint: str, token: str, index: str, payload: dict) -> dict:
    request = Request(
        f"{endpoint.rstrip('/')}/indexes/{quote(index, safe='')}/docs/search?api-version={SEARCH_API_VERSION}",
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json; charset=utf-8",
        },
    )
    try:
        with urlopen(request, timeout=120) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        message = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Search failed: {error.code} {message}") from None
    except URLError as error:
        raise RuntimeError(f"Search transport failure: {error}") from None


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def embed_queries(
    endpoint: str,
    deployment: str,
    queries: list[str],
    client_id: str | None,
    vector_dimensions: int,
) -> list[list[float]]:
    with DefaultAzureCredential(managed_identity_client_id=client_id, require_envvar=True) as credential:
        provider = get_bearer_token_provider(credential, "https://cognitiveservices.azure.com/.default")
        with AzureOpenAI(
            azure_endpoint=endpoint,
            api_version=OPENAI_API_VERSION,
            azure_ad_token_provider=provider,
            timeout=30.0,
            max_retries=0,
        ) as client:
            vectors = []
            for question in queries:
                response = client.embeddings.create(model=deployment, input=question)
                if len(response.data) != 1 or len(response.data[0].embedding) != vector_dimensions:
                    raise ValueError("Invalid embedding response for probe query.")
                vectors.append(response.data[0].embedding)
            return vectors


def score(
    probes: list[dict], vectors: list[list[float]], search_endpoint: str, search_token: str, index: str
) -> tuple[dict, list[dict]]:
    hits5 = 0
    hits10 = 0
    details = []
    for probe, vector in zip(probes, vectors):
        result = search_request(
            search_endpoint,
            search_token,
            index,
            {
                "count": False,
                "top": 10,
                "select": "chunk_id,parent_doc_id,section_path",
                "vectorQueries": [{"kind": "vector", "fields": "contentVector", "k": 10, "vector": vector}],
            },
        )
        values = result.get("value", [])
        top10_ids = [item.get("chunk_id") for item in values]
        top5_ids = top10_ids[:5]
        expected_chunk = probe["expected_chunk_id"]
        acceptable_chunks = [expected_chunk, *probe.get("acceptable_chunk_ids", [])]
        expected_parent = probe["expected_parent_doc_id"]
        expected_path = probe["expected_section_path"]
        hit5 = any(chunk_id in top5_ids for chunk_id in acceptable_chunks)
        hit10 = any(chunk_id in top10_ids for chunk_id in acceptable_chunks)
        if not hit10:
            for item in values:
                if item.get("parent_doc_id") == expected_parent and item.get("section_path") == expected_path:
                    hit10 = True
                    if values.index(item) < 5:
                        hit5 = True
                    break
        hits5 += int(hit5)
        hits10 += int(hit10)
        details.append(
            {
                "id": probe["id"],
                "category": probe["category"],
                "hit_at_5": hit5,
                "hit_at_10": hit10,
                "expected_chunk_id": expected_chunk,
                "acceptable_chunk_ids": acceptable_chunks,
                "top10_chunk_ids": top10_ids,
            }
        )
    count = len(probes)
    summary = {
        "rows": count,
        "recall_at_5": round(hits5 / count, 4),
        "recall_at_10": round(hits10 / count, 4),
    }
    return summary, details


def main() -> int:
    parser = argparse.ArgumentParser(description="Score probe set Recall@5/10 for a search index.")
    parser.add_argument("--probe", type=Path, default=Path("evals/probe-v1.jsonl"))
    parser.add_argument("--search-endpoint", required=True)
    parser.add_argument("--index-name", required=True)
    parser.add_argument("--openai-endpoint", required=True)
    parser.add_argument("--embedding-deployment", default="text-embedding-3-small")
    parser.add_argument("--vector-dimensions", type=int, default=1536)
    parser.add_argument("--client-id", default="")
    parser.add_argument("--summary", type=Path, default=Path("evals/recall-summary.json"))
    parser.add_argument("--details", type=Path, default=Path("evals/recall-details.jsonl"))
    args = parser.parse_args()
    try:
        probes = load_jsonl(args.probe)
        vectors = embed_queries(
            args.openai_endpoint,
            args.embedding_deployment,
            [item["question"] for item in probes],
            args.client_id or None,
            args.vector_dimensions,
        )
        with DefaultAzureCredential() as credential:
            search_token = credential.get_token("https://search.azure.com/.default").token
        summary, details = score(probes, vectors, args.search_endpoint, search_token, args.index_name)
        args.summary.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        args.details.write_text("\n".join(json.dumps(item) for item in details) + "\n", encoding="utf-8")
    except (OSError, ValueError, RuntimeError, json.JSONDecodeError) as error:
        print(f"Recall scoring failed: {error}", file=sys.stderr)
        return 1
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
