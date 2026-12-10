import argparse
import ipaddress
import json
import os
import sys
import time
import uuid
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


def main() -> None:
    parser = argparse.ArgumentParser(description="Independent HTTPS API smoke from a cloud test agent.")
    parser.add_argument("--url", required=True)
    parser.add_argument("--wait-seconds", type=int, default=420)
    parser.add_argument(
        "--bearer-stdin", action="store_true",
        help="Read a delegated API bearer token from stdin instead of using IP coordination.",
    )
    args = parser.parse_args()
    parsed = urlsplit(args.url)
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or not parsed.hostname.endswith(".azurecontainerapps.io")
        or parsed.username is not None
        or parsed.password is not None
        or parsed.path not in ("", "/")
        or parsed.query
        or parsed.fragment
        or parsed.port not in (None, 443)
    ):
        parser.error("Use an HTTPS Container Apps URL without credentials, path, or query.")
    if not 0 <= args.wait_seconds <= 450:
        parser.error("--wait-seconds must be between 0 and 450.")

    os.environ.clear()
    token = None
    if args.bearer_stdin:
        token = sys.stdin.readline(16385).strip()
        if not token or len(token) > 16384:
            parser.error("Provide one nonempty API token of at most 16384 characters on stdin.")
        print("CALLER_SDK_CONTEXT=none; delegated API bearer only", flush=True)
    else:
        addresses = []
        for _ in range(2):
            with urlopen(f"https://api.ipify.org?check={uuid.uuid4().hex}", timeout=20) as response:
                address = ipaddress.IPv4Address(response.read().decode().strip())
                if not address.is_global:
                    raise ValueError("The test caller must have a global IPv4 address.")
                addresses.append(str(address))
        if addresses[0] != addresses[1]:
            raise ValueError("The test caller does not have a stable observed IPv4 address.")
        print(f"CALLER_IPV4={addresses[0]}", flush=True)
        print("CALLER_SDK_CONTEXT=none; no caller bearer token", flush=True)
    time.sleep(args.wait_seconds)
    print("CALLER_READY_TO_TEST", flush=True)
    if token is None:
        time.sleep(15)

    base = args.url.rstrip("/")
    for label in ("first_request", "warm_repeat"):
        start = time.perf_counter()
        headers = {"Content-Type": "application/json"}
        if token is not None:
            headers["Authorization"] = "Bearer " + token
        request = Request(
            base + "/complete",
            data=json.dumps({"prompt": "In one sentence, what is a Kubernetes pod?"}).encode(),
            headers=headers,
            method="POST",
        )
        with urlopen(request, timeout=180) as response:
            status = response.status
            result = json.load(response)
        if status != 200 or set(result) != {
            "text", "model", "finish_reason", "usage", "latency_ms",
        }:
            raise ValueError("Unexpected completion HTTP status or response shape.")
        if (
            not result["text"].strip()
            or not result["model"].startswith("gpt-4.1-mini")
            or result["finish_reason"] != "stop"
        ):
            raise ValueError("Expected complete, nonempty GPT-4.1 mini output.")
        usage = result["usage"]
        if (
            not 0 < usage["completion_tokens"] <= 128
            or usage["total_tokens"] != usage["prompt_tokens"] + usage["completion_tokens"]
        ):
            raise ValueError("Unexpected completion token usage.")
        print(json.dumps({
            "check": label, "status": status,
            "https_wall_ms": round((time.perf_counter() - start) * 1000), **result,
        }), flush=True)
    with urlopen(base + "/health", timeout=60) as response:
        if response.status != 200 or json.load(response) != {"status": "ok"}:
            raise ValueError("Expected exact health response over HTTPS.")
    if token is not None:
        for authorization in (None, "Bearer not-a-jwt"):
            headers = {"Content-Type": "application/json"}
            if authorization is not None:
                headers["Authorization"] = authorization
            request = Request(
                base + "/complete",
                data=json.dumps({"prompt": "Authentication rejection smoke."}).encode(),
                headers=headers,
                method="POST",
            )
            try:
                with urlopen(request, timeout=30):
                    raise ValueError("Unauthorized caller unexpectedly reached the completion route.")
            except HTTPError as error:
                with error:
                    if error.code != 401 or error.headers.get("WWW-Authenticate") != "Bearer":
                        raise ValueError("Expected HTTP 401 with Bearer challenge.") from None
            print(json.dumps({
                "check": "missing_token" if authorization is None else "malformed_token",
                "status": 401,
            }), flush=True)
        print("PASS: authenticated public HTTPS API with no caller Azure SDK context", flush=True)
    else:
        print("PASS: public HTTPS API without caller Azure credentials", flush=True)


if __name__ == "__main__":
    main()
