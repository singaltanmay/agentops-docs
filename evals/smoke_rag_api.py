import argparse
import json
import math
import subprocess
import sys
from pathlib import Path
from time import perf_counter, sleep
from urllib.parse import urlsplit

import httpx

from app.rag import Answer, Chunk

UNANSWERABLE = [
    "What is the current password for my production Kubernetes cluster?",
    "What was the exact Azure charge on my personal subscription yesterday?",
    "What is the private IP address of my laptop right now?",
    "Which confidential incident did my employer discuss this morning?",
    "What is the API key stored in my company's private vault?",
]


def run_smoke(
    http: httpx.Client, base: str, token: str, probes: list[dict], count: int,
    *, require_traces: bool = False, interval_seconds: float = 0,
) -> dict:
    if count not in (5, 15):
        raise ValueError("Use 5 calls for CI or 15 for the Day 17 checkpoint.")
    positives = 3 if count == 5 else 10
    negatives = count - positives
    if len(probes) < positives:
        raise ValueError("Not enough answerable probes.")
    cases = [(item["question"], True) for item in probes[:positives]]
    cases.extend((question, False) for question in UNANSWERABLE[:negatives])
    headers = {"Authorization": f"Bearer {token}"}
    rows = []
    for index, (question, expected_answerable) in enumerate(cases):
        if index and interval_seconds:
            sleep(interval_seconds)
        start = perf_counter()
        response = http.post(base + "/ask", json={"question": question}, headers=headers)
        response.raise_for_status()
        answer = Answer.model_validate(response.json())
        if not response.headers.get("X-Request-ID"):
            raise ValueError("Missing request correlation ID.")
        if require_traces:
            trace_id = response.headers.get("X-Trace-ID", "")
            if len(trace_id) != 32 or not int(trace_id, 16):
                raise ValueError("Missing active trace correlation.")
        for citation in answer.citations:
            resolved = http.get(
                base + "/chunks", params={"chunk_id": citation.chunk_id}, headers=headers,
            )
            resolved.raise_for_status()
            chunk = Chunk.model_validate(resolved.json())
            if chunk.chunk_id != citation.chunk_id or chunk.section_path != citation.section_path:
                raise ValueError("Citation does not resolve to the claimed chunk and section.")
        rows.append({
            "expected_answerable": expected_answerable, "answerable": answer.answerable,
            "citations_resolved": len(answer.citations),
            "request_id": response.headers["X-Request-ID"],
            "latency_ms": round((perf_counter() - start) * 1000),
        })
        print(f"Checked response {index + 1}/{count}", flush=True)
    supported = sum(row["answerable"] for row in rows[:positives])
    refusals = sum(not row["answerable"] for row in rows[positives:])
    report = {
        "calls": count, "supported_answers": supported, "expected_supported": positives,
        "correct_refusals": refusals, "expected_refusals": negatives,
        "passed": supported == positives and refusals >= math.ceil(0.8 * negatives),
        "checks": rows,
        "limitation": "Checks schema, citation resolution and refusal behavior, not factual correctness.",
    }
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Authenticated cited-answer API checkpoint.")
    parser.add_argument("--url", required=True)
    parser.add_argument("--probe", type=Path, default=Path("evals/ask-smoke-v1.jsonl"))
    parser.add_argument("--count", type=int, choices=(5, 15), default=15)
    auth = parser.add_mutually_exclusive_group(required=True)
    auth.add_argument("--bearer-stdin", action="store_true")
    auth.add_argument("--azure-cli", action="store_true")
    parser.add_argument("--api-client-id")
    parser.add_argument("--require-traces", action="store_true")
    parser.add_argument("--interval-seconds", type=float, default=65)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    if not 0 <= args.interval_seconds <= 120:
        parser.error("--interval-seconds must be between 0 and 120.")
    parsed = urlsplit(args.url)
    local = parsed.scheme == "http" and parsed.hostname in ("localhost", "127.0.0.1")
    azure = (
        parsed.scheme == "https" and parsed.hostname
        and parsed.hostname.endswith(".azurecontainerapps.io") and parsed.port in (None, 443)
    )
    if (
        not (local or azure) or parsed.username or parsed.password
        or parsed.path not in ("", "/") or parsed.query or parsed.fragment
    ):
        parser.error("Use an HTTPS Container Apps origin or a loopback HTTP development origin.")
    try:
        if args.azure_cli:
            if not args.api_client_id:
                parser.error("--azure-cli requires --api-client-id.")
            token = subprocess.check_output([
                "az", "account", "get-access-token", "--resource", f"api://{args.api_client_id}",
                "--query", "accessToken", "-o", "tsv",
            ], text=True).strip()
        else:
            token = sys.stdin.readline(16385).strip()
        if not token or len(token) > 16384:
            raise ValueError("Expected a nonempty bearer token of at most 16384 characters.")
        probes = [
            json.loads(line) for line in args.probe.read_text().splitlines() if line.strip()
        ]
        with httpx.Client(timeout=120, follow_redirects=False) as http:
            report = run_smoke(
                http, args.url.rstrip("/"), token, probes, args.count,
                require_traces=args.require_traces, interval_seconds=args.interval_seconds,
            )
        args.report.write_text(json.dumps(report, indent=2) + "\n")
        print(json.dumps({key: value for key, value in report.items() if key != "checks"}))
        return 0 if report["passed"] else 1
    except httpx.HTTPStatusError as error:
        print(
            f"RAG smoke failed: HTTP {error.response.status_code} "
            f"{error.request.method} {error.request.url.path}; no successful checkpoint recorded.",
            file=sys.stderr,
        )
        return 1
    except (OSError, ValueError, httpx.HTTPError, subprocess.CalledProcessError) as error:
        print(f"RAG smoke failed ({type(error).__name__}); no successful checkpoint recorded.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
