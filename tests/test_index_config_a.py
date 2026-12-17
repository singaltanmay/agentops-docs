import unittest
from unittest.mock import patch

from ingestion.index_config_a import (
    build_index_schema,
    compute_pacing_delay,
    encode_doc_key,
    ensure_index,
    upload_documents,
)


class IndexConfigATests(unittest.TestCase):
    def test_existing_index_requires_explicit_replacement(self):
        with patch("ingestion.index_config_a.search_request", return_value=(200, {})) as request:
            with self.assertRaisesRegex(ValueError, "already exists"):
                ensure_index("https://search", "token", "existing", 1536)
        self.assertEqual(request.call_count, 1)

    def test_encode_doc_key_is_search_safe(self):
        key = encode_doc_key("content/en/docs/concepts/_index.md#s0000#c0000")
        self.assertNotIn("/", key)
        self.assertNotIn("\\", key)
        self.assertNotIn(".", key)

    def test_index_schema_contains_semantic_configuration(self):
        schema = build_index_schema("index", 3072)
        vector_field = next(field for field in schema["fields"] if field["name"] == "contentVector")

        self.assertEqual(vector_field["dimensions"], 3072)
        self.assertEqual(schema["semantic"]["defaultConfiguration"], "semantic-config")
        self.assertEqual(
            schema["semantic"]["configurations"][0]["prioritizedFields"]["titleField"]["fieldName"],
            "title",
        )
        content_field = next(field for field in schema["fields"] if field["name"] == "content")
        self.assertTrue(content_field["retrievable"])

    def test_compute_pacing_delay_when_within_budget(self):
        delay = compute_pacing_delay(1000, 2000, 9000, 12.5)
        self.assertEqual(delay, 0)

    def test_compute_pacing_delay_when_over_budget(self):
        delay = compute_pacing_delay(8500, 1000, 9000, 45.2)
        self.assertEqual(delay, 15)

    def test_upload_reduces_batch_size_after_transport_failures(self):
        documents = [{"chunk_id": f"c{i}"} for i in range(120)]
        accepted_batch_sizes = []

        def fake_search_request(endpoint, token, method, path, payload=None):
            batch_len = len(payload["value"])
            accepted_batch_sizes.append(batch_len)
            if batch_len > 50:
                raise RuntimeError("Search POST /indexes/x/docs/index transport failure: reset")
            return 200, {"value": [{"status": True} for _ in payload["value"]]}

        with patch("ingestion.index_config_a.search_request", side_effect=fake_search_request):
            upload_documents("https://search", lambda: "token", "idx", documents, batch_size=120)

        self.assertIn(120, accepted_batch_sizes)
        self.assertTrue(any(size <= 50 for size in accepted_batch_sizes))

    def test_upload_uses_token_provider_for_each_batch(self):
        documents = [{"chunk_id": "c0"}, {"chunk_id": "c1"}, {"chunk_id": "c2"}]
        token_calls = []
        seen_paths = []

        def token_provider():
            token_calls.append("called")
            return "token"

        def fake_search_request(endpoint, token, method, path, payload=None):
            seen_paths.append(path)
            return 200, {"value": [{"status": True} for _ in payload["value"]]}

        with patch("ingestion.index_config_a.search_request", side_effect=fake_search_request):
            upload_documents("https://search", token_provider, "idx", documents, batch_size=2)

        self.assertEqual(len(token_calls), 2)
        self.assertTrue(all("allowUnsafeKeys=true" in path for path in seen_paths))


if __name__ == "__main__":
    unittest.main()
