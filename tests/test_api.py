import json
import os
import unittest
from contextlib import ExitStack
from types import SimpleNamespace
from unittest.mock import patch

import httpx
from azure.core.exceptions import ClientAuthenticationError
from fastapi.testclient import TestClient
from openai import APIConnectionError, APIStatusError, APITimeoutError
from openai.types.chat import ChatCompletion, ChatCompletionMessage
from openai.types.chat.chat_completion import Choice
from openai.types.completion_usage import CompletionUsage, PromptTokensDetails
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.trace import SpanKind

from app.main import SYSTEM_PROMPT, Settings, create_app
from app.rag import Answer, Chunk


def completion() -> ChatCompletion:
    return ChatCompletion(
        id="test-completion",
        created=0,
        object="chat.completion",
        model="gpt-4.1-mini-2025-04-14",
        choices=[
            Choice(
                index=0, finish_reason="stop",
                message=ChatCompletionMessage(role="assistant", content="A pod runs containers."),
            )
        ],
        usage=CompletionUsage(
            prompt_tokens=20, completion_tokens=8, total_tokens=28,
            prompt_tokens_details=PromptTokensDetails(cached_tokens=0),
        ),
    )


class ApiTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(patch.dict(os.environ, {
            "AZURE_OPENAI_ENDPOINT": "https://example.openai.azure.com/",
            "AZURE_TOKEN_CREDENTIALS": "AzureCliCredential",
            "AZURE_OPENAI_CHAT_DEPLOYMENT": "gpt-4.1-mini",
        }, clear=True))
        self.credential = stack.enter_context(patch("app.main.DefaultAzureCredential"))
        self.provider = stack.enter_context(patch("app.main.get_bearer_token_provider"))
        self.sdk = stack.enter_context(patch("app.main.AzureOpenAI"))
        self.create = self.sdk.return_value.__enter__.return_value.chat.completions.create
        self.create.return_value = completion()
        self.application = create_app()
        self.client = stack.enter_context(TestClient(self.application))

    def test_health_is_exact_and_does_not_call_model(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})
        self.create.assert_not_called()

    def test_completion_shape_and_server_controlled_model_limits(self):
        response = self.client.post("/complete", json={"prompt": " What is a pod? "})
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(set(body), {"text", "model", "finish_reason", "usage", "latency_ms"})
        self.assertEqual(body["text"], "A pod runs containers.")
        self.assertEqual(body["usage"], {
            "prompt_tokens": 20, "completion_tokens": 8, "total_tokens": 28, "cached_tokens": 0,
        })
        self.assertGreaterEqual(body["latency_ms"], 0)
        self.create.assert_called_once_with(
            model="gpt-4.1-mini",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": "What is a pod?"},
            ],
            max_tokens=128, temperature=0,
        )

    def test_request_validation_makes_no_model_calls(self):
        for payload in [
            {}, {"prompt": ""}, {"prompt": "   "}, {"prompt": "a" * 2001},
            {"prompt": 5}, {"prompt": None}, {"prompt": "hi", "max_tokens": 9999},
            {"prompt": "hi", "model": "another-model"},
        ]:
            with self.subTest(payload=payload):
                self.assertEqual(self.client.post("/complete", json=payload).status_code, 422)
        self.create.assert_not_called()

    def test_accepts_exact_input_boundary(self):
        self.assertEqual(
            self.client.post("/complete", json={"prompt": "a" * 2000}).status_code, 200
        )

    def test_rag_routes_are_explicitly_unavailable_until_configured(self):
        self.assertEqual(self.client.post("/ask", json={"question": "What is a pod?"}).status_code, 503)
        self.assertEqual(self.client.get("/chunks", params={"chunk_id": "c1"}).status_code, 503)
        self.assertEqual(self.client.post("/ask", json={
            "question": "What is a pod?", "model": "override",
        }).status_code, 422)
        self.create.assert_not_called()

    def test_ask_preserves_contract_correlation_busy_gate_and_explicit_errors(self):
        from unittest.mock import Mock

        service = Mock()
        service.ask.return_value = Answer(
            answer="A pod runs containers.", answerable=True,
            citations=[{"chunk_id": "c1", "section_path": ["Pods"]}],
        )
        self.application.state.rag = service
        response = self.client.post("/ask", json={"question": " What is a pod? "})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(set(response.json()), {"answer", "citations", "answerable"})
        self.assertEqual(len(response.headers["X-Request-ID"]), 36)
        service.ask.assert_called_once_with("What is a pod?")
        slot = self.application.state.completion_slot
        slot.acquire()
        try:
            self.assertEqual(self.client.post("/ask", json={"question": "pod"}).status_code, 429)
        finally:
            slot.release()
        service.ask.side_effect = ValueError("private malformed answer")
        with self.assertLogs("agentops.api", level="ERROR") as logs:
            response = self.client.post("/ask", json={"question": "pod"})
        self.assertEqual(response.status_code, 502)
        self.assertNotIn("private malformed answer", response.text + str(logs.output))

    def test_explicit_credential_and_token_provider_wiring(self):
        self.credential.assert_called_once_with(managed_identity_client_id=None, require_envvar=True)
        self.provider.assert_called_once_with(
            self.credential.return_value.__enter__.return_value,
            "https://cognitiveservices.azure.com/.default",
        )
        self.assertIs(
            self.sdk.call_args.kwargs["azure_ad_token_provider"], self.provider.return_value
        )
        self.assertEqual(self.sdk.call_args.kwargs["max_retries"], 0)
        self.assertEqual(self.sdk.call_args.kwargs["timeout"], 30.0)

    def test_busy_rejects_without_calling_model(self):
        slot = self.application.state.completion_slot
        slot.acquire()
        try:
            response = self.client.post("/complete", json={"prompt": "hi"})
        finally:
            slot.release()
        self.assertEqual(response.status_code, 429)
        self.assertEqual(response.headers["retry-after"], "1")
        self.create.assert_not_called()

    def test_upstream_errors_are_explicit_and_do_not_leak_diagnostics(self):
        request = httpx.Request("POST", "https://example.openai.azure.com")
        cases = [
            (ClientAuthenticationError("sensitive diagnostic"), 503),
            (APIConnectionError(message="sensitive diagnostic", request=request), 502),
            (APITimeoutError(request=request), 504),
        ]
        for upstream, outward in [(400, 422), (401, 503), (403, 503), (404, 502), (429, 503), (500, 502)]:
            cases.append((APIStatusError(
                "sensitive diagnostic", response=httpx.Response(upstream, request=request), body=None
            ), outward))
        for error, expected in cases:
            with self.subTest(error=type(error).__name__, status=expected):
                self.create.side_effect = error
                with self.assertLogs("agentops.api", level="ERROR") as logs:
                    response = self.client.post("/complete", json={"prompt": "hi"})
                self.assertEqual(response.status_code, expected)
                self.assertNotIn("sensitive diagnostic", response.text)
                self.assertNotIn("sensitive diagnostic", " ".join(logs.output))
        self.create.side_effect = None
        self.assertEqual(self.client.post("/complete", json={"prompt": "hi"}).status_code, 200)

    def test_rejects_invalid_upstream_results(self):
        for field in ("choices", "usage", "content"):
            result = completion()
            if field == "choices":
                result.choices = []
            elif field == "usage":
                result.usage = None
            else:
                result.choices[0].message.content = None
            self.create.return_value = result
            with self.subTest(field=field), self.assertLogs("agentops.api", level="ERROR"):
                self.assertEqual(
                    self.client.post("/complete", json={"prompt": "hi"}).status_code, 502
                )

    def test_content_filter_is_not_a_success(self):
        self.create.return_value.choices[0].finish_reason = "content_filter"
        with self.assertLogs("agentops.api", level="WARNING"):
            self.assertEqual(
                self.client.post("/complete", json={"prompt": "hi"}).status_code, 422
            )

    def test_length_limit_is_explicit_in_result(self):
        self.create.return_value.choices[0].finish_reason = "length"
        response = self.client.post("/complete", json={"prompt": "hi"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["finish_reason"], "length")

    def test_sdk_and_credential_close_at_shutdown(self):
        self.client.__exit__(None, None, None)
        self.sdk.return_value.__exit__.assert_called_once()
        self.credential.return_value.__exit__.assert_called_once()

    def test_managed_identity_is_passed_to_the_credential(self):
        with patch.dict(os.environ, {
            "AZURE_TOKEN_CREDENTIALS": "ManagedIdentityCredential",
            "AZURE_CLIENT_ID": "selected-client",
        }):
            with TestClient(create_app()) as client:
                self.assertEqual(client.get("/health").status_code, 200)
        self.credential.assert_called_with(
            managed_identity_client_id="selected-client", require_envvar=True
        )

    def test_request_traces_are_keyless_and_exclude_content_and_probes(self):
        exporter = InMemorySpanExporter()
        connection = "InstrumentationKey=00000000-0000-0000-0000-000000000001"
        with (
            patch.dict(os.environ, {"APPLICATIONINSIGHTS_CONNECTION_STRING": connection}),
            patch("app.main.AzureMonitorTraceExporter", return_value=exporter) as factory,
        ):
            application = create_app()
            with TestClient(application) as client:
                client.get("/health")
                client.post(
                    "/complete", json={"prompt": "private-prompt-marker"},
                    headers={
                        "Authorization": "Bearer private-auth-marker",
                        "X-Private": "private-header-marker",
                    },
                )
                client.post("/complete", json={
                    "prompt": "private-invalid-prompt-marker", "extra": "private-field-marker",
                })
        factory.assert_called_once_with(
            connection_string=connection,
            credential=self.credential.return_value.__enter__.return_value,
            tracer_provider=application.state.tracer_provider,
            disable_offline_storage=True,
        )
        spans = exporter.get_finished_spans()
        self.assertEqual(len(spans), 2)
        self.assertTrue(all(span.kind == SpanKind.SERVER for span in spans))
        successful = next(span for span in spans if "gen_ai.usage.input_tokens" in (span.attributes or {}))
        self.assertEqual(successful.attributes["gen_ai.usage.input_tokens"], 20)
        self.assertEqual(successful.attributes["gen_ai.usage.output_tokens"], 8)
        exported = json.dumps([
            {"attributes": dict(span.attributes or {}), "events": [str(e) for e in span.events]}
            for span in spans
        ])
        for forbidden in [
            "private-prompt-marker", "private-invalid-prompt-marker", "private-field-marker",
            "private-auth-marker", "private-header-marker",
            "A pod runs containers.", SYSTEM_PROMPT, "Authorization", "Bearer",
        ]:
            self.assertNotIn(forbidden, exported)

    def test_rag_stages_share_request_trace_without_exporting_private_content(self):
        exporter = InMemorySpanExporter()
        answer = {
            "answer": "private-answer-marker", "answerable": True,
            "citations": [{"chunk_id": "c1", "section_path": ["Pods"]}],
        }
        self.create.return_value.choices[0].message.content = json.dumps({
            **answer, "citations": ["c1"],
        })
        sdk = self.sdk.return_value.__enter__.return_value
        sdk.embeddings.create.return_value = SimpleNamespace(
            data=[SimpleNamespace(embedding=[0.1, 0.2])],
            usage=SimpleNamespace(prompt_tokens=5),
        )
        with (
            patch.dict(os.environ, {
                "APPLICATIONINSIGHTS_CONNECTION_STRING": "InstrumentationKey=00000000-0000-0000-0000-000000000001",
                "AZURE_SEARCH_ENDPOINT": "https://example.search.windows.net",
                "AZURE_SEARCH_INDEX": "index", "RAG_MODE": "hybrid", "RAG_TOP_K": "5",
                "AZURE_OPENAI_EMBEDDING_DEPLOYMENT": "embed", "RAG_VECTOR_DIMENSIONS": "2",
            }),
            patch("app.main.AzureMonitorTraceExporter", return_value=exporter),
        ):
            application = create_app()
            with TestClient(application) as client, patch.object(
                application.state.rag, "search", return_value=[Chunk(
                    chunk_id="c1", parent_doc_id="doc", title="Pods", section_path=["Pods"],
                    source_url="https://kubernetes.io/docs/", content="private-evidence-marker",
                )],
            ):
                response = client.post("/ask", json={"question": "private-question-marker"})
                self.assertEqual(response.status_code, 200)
                self.assertNotEqual(response.headers["X-Trace-ID"], "0" * 32)
                self.create.return_value.choices[0].message.content = "private-malformed-marker"
                with self.assertLogs("agentops.api", level="ERROR"):
                    self.assertEqual(
                        client.post("/ask", json={"question": "private-question-marker"}).status_code, 502,
                    )
        spans = exporter.get_finished_spans()
        successful = next(span for span in spans if span.attributes.get("rag.answerable") is True
                          and span.kind == SpanKind.SERVER)
        children = [span for span in spans if span.parent and span.parent.span_id == successful.context.span_id]
        self.assertEqual({span.name for span in children}, {
            "rag.embed", "rag.retrieve", "rag.generate", "rag.validate",
        })
        self.assertTrue(all(span.context.trace_id == successful.context.trace_id for span in children))
        serialized = str([
            (span.attributes, span.events, span.status.description) for span in spans
        ])
        for forbidden in (
            "private-answer-marker", "private-evidence-marker",
            "private-question-marker", "private-malformed-marker",
        ):
            self.assertNotIn(forbidden, serialized)

    def test_telemetry_disabled_without_connection_and_empty_setting_is_rejected(self):
        with patch("app.main.AzureMonitorTraceExporter") as factory:
            with TestClient(create_app()) as client:
                client.get("/health")
        factory.assert_not_called()
        with patch.dict(os.environ, {"APPLICATIONINSIGHTS_CONNECTION_STRING": ""}):
            with self.assertRaises(ValueError):
                create_app()


class SettingsTests(unittest.TestCase):
    def test_requires_endpoint_and_explicit_credential_mode(self):
        for env in [
            {},
            {"AZURE_OPENAI_ENDPOINT": "https://example.openai.azure.com"},
            {
                "AZURE_OPENAI_ENDPOINT": "https://example.openai.azure.com",
                "AZURE_TOKEN_CREDENTIALS": "prod",
            },
            {
                "AZURE_OPENAI_ENDPOINT": "http://example.openai.azure.com",
                "AZURE_TOKEN_CREDENTIALS": "AzureCliCredential",
            },
            {
                "AZURE_OPENAI_ENDPOINT": "https://example.openai.azure.com",
                "AZURE_TOKEN_CREDENTIALS": "AzureCliCredential",
                "AZURE_OPENAI_CHAT_DEPLOYMENT": "",
            },
        ]:
            with self.subTest(env=env), patch.dict(os.environ, env, clear=True):
                with self.assertRaises(ValueError):
                    Settings.from_env()

    def test_managed_identity_requires_and_selects_client_id(self):
        with patch.dict(os.environ, {
            "AZURE_OPENAI_ENDPOINT": "https://example.openai.azure.com/",
            "AZURE_TOKEN_CREDENTIALS": "ManagedIdentityCredential",
        }, clear=True):
            with self.assertRaises(ValueError):
                Settings.from_env()
            os.environ["AZURE_CLIENT_ID"] = "selected-client"
            self.assertEqual(Settings.from_env().client_id, "selected-client")


if __name__ == "__main__":
    unittest.main()
