import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import httpx
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from pydantic import ValidationError

from app.feedback import Feedback, FeedbackSettings, FeedbackStore
from app.rag import Answer, RagService, RagSettings
from tests.test_api import completion

CHUNK = {
    "chunk_id": "doc#s0#c0", "parent_doc_id": "doc#s0", "title": "Pods",
    "section_path": ["Pods"], "source_url": "https://kubernetes.io/docs/concepts/workloads/pods/",
    "content": "private-evidence-marker",
}
ANSWER = {
    "answer": "A pod runs containers.",
    "citations": [{"chunk_id": CHUNK["chunk_id"], "section_path": ["Pods"]}],
    "answerable": True,
}
GENERATED_ANSWER = {**ANSWER, "citations": [CHUNK["chunk_id"]]}


class RagTests(unittest.TestCase):
    def setUp(self):
        self.sdk = Mock()
        self.credential = Mock()
        self.http = Mock()
        self.http.post.return_value = httpx.Response(
            200, json={"value": [CHUNK]}, request=httpx.Request("POST", "https://search"),
        )
        self.sdk.embeddings.create.return_value = SimpleNamespace(
            data=[SimpleNamespace(embedding=[0.1, 0.2])],
            usage=SimpleNamespace(prompt_tokens=5),
        )
        self.sdk.chat.completions.create.return_value = completion()
        self.sdk.chat.completions.create.return_value.choices[0].message.content = json.dumps(GENERATED_ANSWER)
        self.exporter = InMemorySpanExporter()
        self.provider = TracerProvider()
        self.provider.add_span_processor(SimpleSpanProcessor(self.exporter))
        self.addCleanup(self.provider.shutdown)
        self.service = RagService(
            RagSettings("https://example.search.windows.net", "index", "hybrid", 5, "embed", 2),
            self.credential, self.http, self.sdk, "gpt-4.1-mini",
            self.provider.get_tracer("test"),
        )

    def test_grounded_answer_uses_strict_schema_and_private_stage_traces(self):
        answer = self.service.ask("private-question-marker")
        self.assertEqual(answer.model_dump(), ANSWER)
        call = self.sdk.chat.completions.create.call_args.kwargs
        self.assertEqual(call["response_format"]["type"], "json_schema")
        self.assertTrue(call["response_format"]["json_schema"]["strict"])
        self.assertLessEqual(len(call["messages"][1]["content"]), 27000)
        spans = self.exporter.get_finished_spans()
        self.assertEqual(
            {span.name for span in spans}, {"rag.embed", "rag.retrieve", "rag.generate", "rag.validate"},
        )
        serialized = str([(span.attributes, span.events, span.status.description) for span in spans])
        self.assertNotIn("private-question-marker", serialized)
        self.assertNotIn("private-evidence-marker", serialized)
        self.assertEqual(self.sdk.embeddings.create.call_args.kwargs["dimensions"], 2)

    def test_unknown_duplicate_or_generated_metadata_citations_are_rejected(self):
        for citation in [
            ["invented"], [CHUNK["chunk_id"], CHUNK["chunk_id"]],
            [{"chunk_id": CHUNK["chunk_id"], "section_path": ["Wrong section"]}],
        ]:
            with self.subTest(citation=citation):
                self.sdk.chat.completions.create.return_value.choices[0].message.content = json.dumps(
                    {**GENERATED_ANSWER, "citations": citation}
                )
                with self.assertRaises(ValueError):
                    self.service.ask("question")

    def test_malformed_truncated_and_platform_refusal_outputs_fail(self):
        result = self.sdk.chat.completions.create.return_value
        for text, reason, refusal in [
            ("not-json", "stop", None), (json.dumps(GENERATED_ANSWER), "length", None),
            (None, "stop", "Policy refusal"),
            (json.dumps({**ANSWER, "citations": []}), "stop", None),
            (json.dumps({**GENERATED_ANSWER, "answerable": False}), "stop", None),
        ]:
            with self.subTest(reason=reason, refusal=refusal):
                result.choices[0].message.content = text
                result.choices[0].message.refusal = refusal
                result.choices[0].finish_reason = reason
                with self.assertRaises(ValueError):
                    self.service.ask("question")
        serialized = str([
            (span.attributes, span.events, span.status.description)
            for span in self.exporter.get_finished_spans()
        ])
        self.assertNotIn("not-json", serialized)

    def test_citation_preserves_all_ancestors_without_model_copying_metadata(self):
        self.http.post.return_value = httpx.Response(
            200, json={"value": [{**CHUNK, "section_path": ["Storage", "Pods"]}]},
            request=httpx.Request("POST", "https://search"),
        )
        answer = self.service.ask("question")
        self.assertTrue(answer.answerable)
        self.assertEqual(answer.citations[0].section_path, ["Storage", "Pods"])

    def test_no_results_refuses_without_generation_and_search_failures_do_not(self):
        self.http.post.return_value = httpx.Response(
            200, json={"value": []}, request=httpx.Request("POST", "https://search"),
        )
        answer = self.service.ask("unknown")
        self.assertFalse(answer.answerable)
        self.assertEqual(answer.citations, [])
        self.sdk.chat.completions.create.assert_not_called()
        self.http.post.return_value = httpx.Response(
            403, request=httpx.Request("POST", "https://search"),
        )
        with self.assertRaises(httpx.HTTPStatusError):
            self.service.ask("question")

    def test_chunk_lookup_escapes_filter_and_never_embeds(self):
        self.service.get_chunk("doc'quote")
        self.assertEqual(
            self.http.post.call_args.kwargs["json"]["filter"], "chunk_id eq 'doc''quote'",
        )
        self.sdk.embeddings.create.assert_not_called()

    def test_context_budget_and_vector_dimensions_are_enforced(self):
        self.http.post.return_value = httpx.Response(
            200, json={"value": [{**CHUNK, "content": "x" * 25000}]},
            request=httpx.Request("POST", "https://search"),
        )
        with self.assertRaisesRegex(ValueError, "budget"):
            self.service.ask("question")
        self.sdk.chat.completions.create.assert_not_called()
        self.sdk.embeddings.create.return_value.data[0].embedding = [0.1]
        with self.assertRaisesRegex(ValueError, "embedding"):
            self.service.ask("question")

    def test_context_limit_counts_json_escaping_not_just_source_characters(self):
        oversized = {**CHUNK, "chunk_id": "oversized", "content": "\u03b1" * 5000}
        self.http.post.return_value = httpx.Response(
            200, json={"value": [oversized, CHUNK]}, request=httpx.Request("POST", "https://search"),
        )
        self.service.ask("question")
        prompt = json.loads(self.sdk.chat.completions.create.call_args.kwargs["messages"][1]["content"])
        self.assertEqual([chunk["chunk_id"] for chunk in prompt["chunks"]], [CHUNK["chunk_id"]])
        self.assertLessEqual(len(json.dumps(prompt["chunks"], separators=(",", ":"))), 24000)

    def test_rag_settings_require_complete_explicit_configuration(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertIsNone(RagSettings.from_env())
            os.environ["RAG_MODE"] = "hybrid"
            with self.assertRaises(ValueError):
                RagSettings.from_env()
        with patch.dict(os.environ, {
            "AZURE_SEARCH_ENDPOINT": "https://example.search.windows.net",
            "AZURE_SEARCH_INDEX": "index", "RAG_MODE": "hybrid", "RAG_TOP_K": "5",
            "AZURE_OPENAI_EMBEDDING_DEPLOYMENT": "embed", "RAG_VECTOR_DIMENSIONS": "1536",
        }, clear=True):
            self.assertEqual(RagSettings.from_env().dimensions, 1536)
            os.environ["AZURE_SEARCH_ENDPOINT"] = "https://attacker.example"
            with self.assertRaises(ValueError):
                RagSettings.from_env()


class FeedbackTests(unittest.TestCase):
    def feedback(self):
        return Feedback(
            request_id="00000000-0000-0000-0000-000000000001",
            question="question", answer="answer", chunk_ids=["c1"], label="partial", reason="missing detail",
        )

    def test_feedback_is_durable_jsonl_and_cloud_errors_propagate(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "feedback.jsonl"
            store = FeedbackStore(FeedbackSettings(None, path), Mock(), Mock())
            identifier = store.save(self.feedback())
            record = json.loads(path.read_text())
            self.assertEqual(record["feedback_id"], identifier)
            self.assertEqual(record["label"], "partial")
            self.assertIn("timestamp", record)
        http = Mock()
        http.put.return_value = httpx.Response(
            403, request=httpx.Request("PUT", "https://storage"),
        )
        store = FeedbackStore(
            FeedbackSettings("https://example.blob.core.windows.net", None), Mock(), http,
        )
        with self.assertRaises(httpx.HTTPStatusError):
            store.save(self.feedback())
        self.assertEqual(http.put.call_args.kwargs["headers"]["If-None-Match"], "*")

    def test_feedback_input_and_configuration_fail_closed(self):
        with self.assertRaises(ValidationError):
            Feedback.model_validate({**self.feedback().model_dump(), "request_id": "x" * 36})
        with patch.dict(os.environ, {
            "FEEDBACK_JSONL_PATH": "/tmp/feedback", "AZURE_TOKEN_CREDENTIALS": "ManagedIdentityCredential",
        }, clear=True):
            with self.assertRaises(ValueError):
                FeedbackSettings.from_env()


if __name__ == "__main__":
    unittest.main()
