import io
import math
import unittest
from unittest.mock import MagicMock, patch

from azure.core.exceptions import ClientAuthenticationError
from openai.types import CreateEmbeddingResponse, Embedding
from openai.types.create_embedding_response import Usage

from ingestion.smoke_embeddings import main, run_smoke_test, validate_endpoint, verify_response


def response(vector: list[float], index: int = 0) -> CreateEmbeddingResponse:
    return CreateEmbeddingResponse(
        data=[Embedding(embedding=vector, index=index, object="embedding")],
        model="text-embedding-3-small",
        object="list",
        usage=Usage(prompt_tokens=6, total_tokens=6),
    )


class EmbeddingSmokeTests(unittest.TestCase):
    def test_accepts_account_endpoint(self):
        self.assertEqual(
            validate_endpoint("https://example.openai.azure.com/"),
            "https://example.openai.azure.com",
        )

    def test_rejects_invalid_endpoints(self):
        for endpoint in [
            "http://example.openai.azure.com",
            "https://example.com",
            "https://example.openai.azure.com.evil.example",
            "https://user:password@example.openai.azure.com",
            "https://example.openai.azure.com:8443",
            "https://example.openai.azure.com/openai/deployments/test",
            "https://example.openai.azure.com?token=value",
            "https://example.openai.azure.com#fragment",
        ]:
            with self.subTest(endpoint=endpoint), self.assertRaises(ValueError):
                validate_endpoint(endpoint)

    def test_verifies_exact_dimensions_without_returning_vector(self):
        result = verify_response(response([0.1] * 1536))
        self.assertEqual(result["dimensions"], 1536)
        self.assertEqual(result["prompt_tokens"], 6)
        self.assertNotIn("embedding", result)

    def test_rejects_wrong_dimensions(self):
        for size in [0, 1535, 1537]:
            with self.subTest(size=size), self.assertRaises(ValueError):
                verify_response(response([0.1] * size))

    def test_rejects_nonfinite_values(self):
        for value in [math.nan, math.inf, -math.inf]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                verify_response(response([value] + [0.1] * 1535))

    def test_rejects_wrong_embedding_count_or_index(self):
        empty = response([0.1] * 1536)
        empty.data = []
        with self.assertRaises(ValueError):
            verify_response(empty)
        multiple = response([0.1] * 1536)
        multiple.data *= 2
        with self.assertRaises(ValueError):
            verify_response(multiple)
        with self.assertRaises(ValueError):
            verify_response(response([0.1] * 1536, index=1))

    @patch("ingestion.smoke_embeddings.run_smoke_test")
    def test_authentication_failure_exits_nonzero_without_dumping_credentials(self, run):
        run.side_effect = ClientAuthenticationError("sensitive diagnostic")
        with (
            patch("sys.argv", ["smoke", "--endpoint", "https://example.openai.azure.com"]),
            patch("sys.stderr", new_callable=io.StringIO) as error_output,
        ):
            self.assertEqual(main(), 1)
        self.assertIn("Authentication failed", error_output.getvalue())
        self.assertNotIn("sensitive diagnostic", error_output.getvalue())

    @patch("ingestion.smoke_embeddings.run_smoke_test")
    def test_invalid_embedding_response_exits_nonzero(self, run):
        run.side_effect = ValueError("Expected exactly 1536 finite embedding values.")
        with (
            patch("sys.argv", ["smoke", "--endpoint", "https://example.openai.azure.com"]),
            patch("sys.stderr", new_callable=io.StringIO) as error_output,
        ):
            self.assertEqual(main(), 1)
        self.assertIn("Embedding verification failed", error_output.getvalue())

    @patch("ingestion.smoke_embeddings.AzureOpenAI")
    @patch("ingestion.smoke_embeddings.get_bearer_token_provider")
    @patch("ingestion.smoke_embeddings.DefaultAzureCredential")
    def test_uses_entra_provider_and_verifies_http_status(self, credential, provider, client):
        raw = MagicMock(status_code=200)
        raw.parse.return_value = response([0.1] * 1536)
        create = client.return_value.__enter__.return_value.embeddings.with_raw_response.create
        create.return_value = raw
        result = run_smoke_test("https://example.openai.azure.com", "text-embedding-3-small")
        self.assertEqual(result["status"], 200)
        provider.assert_called_once_with(
            credential.return_value.__enter__.return_value,
            "https://cognitiveservices.azure.com/.default",
        )
        self.assertIs(client.call_args.kwargs["azure_ad_token_provider"], provider.return_value)
        create.assert_called_once_with(
            model="text-embedding-3-small", input="Kubernetes pods run containers."
        )
        raw.status_code = 201
        with self.assertRaises(ValueError):
            run_smoke_test("https://example.openai.azure.com", "text-embedding-3-small")


if __name__ == "__main__":
    unittest.main()
