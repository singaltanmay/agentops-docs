import argparse
import json
import math
import sys

from azure.core.exceptions import ClientAuthenticationError
from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from openai import APIConnectionError, APIStatusError, AzureOpenAI
from openai.types import CreateEmbeddingResponse

from app.azure_openai import validate_endpoint


def verify_response(response: CreateEmbeddingResponse) -> dict[str, int | str]:
    if len(response.data) != 1 or response.data[0].index != 0:
        raise ValueError("Expected exactly one embedding at index 0.")
    vector = response.data[0].embedding
    if len(vector) != 1536 or not all(math.isfinite(value) for value in vector):
        raise ValueError("Expected exactly 1536 finite embedding values.")
    return {
        "model": response.model,
        "dimensions": len(vector),
        "prompt_tokens": response.usage.prompt_tokens,
    }


def run_smoke_test(endpoint: str, deployment: str) -> dict[str, int | str]:
    endpoint = validate_endpoint(endpoint)
    with DefaultAzureCredential() as credential:
        token_provider = get_bearer_token_provider(
            credential, "https://cognitiveservices.azure.com/.default"
        )
        with AzureOpenAI(
            azure_endpoint=endpoint,
            api_version="2024-02-01",
            azure_ad_token_provider=token_provider,
            max_retries=0,
            timeout=30.0,
        ) as client:
            raw = client.embeddings.with_raw_response.create(
                model=deployment, input="Kubernetes pods run containers."
            )
            if raw.status_code != 200:
                raise ValueError(f"Expected HTTP 200, received {raw.status_code}.")
            return {"status": raw.status_code, **verify_response(raw.parse())}


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify keyless Azure OpenAI embeddings.")
    parser.add_argument("--endpoint", required=True, type=validate_endpoint)
    parser.add_argument("--deployment", default="text-embedding-3-small")
    args = parser.parse_args()
    try:
        result = run_smoke_test(args.endpoint, args.deployment)
    except ClientAuthenticationError:
        print("Authentication failed. Run az login and check the selected credential.", file=sys.stderr)
        return 1
    except APIStatusError as error:
        print(
            f"Azure OpenAI returned HTTP {error.status_code}. Check the deployment, "
            "resource-scoped OpenAI User role, and RBAC propagation.",
            file=sys.stderr,
        )
        return 1
    except APIConnectionError:
        print("Azure OpenAI connection failed. Check connectivity and the endpoint.", file=sys.stderr)
        return 1
    except ValueError as error:
        print(f"Embedding verification failed: {error}", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
