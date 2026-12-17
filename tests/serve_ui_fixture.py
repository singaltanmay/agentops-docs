"""Local UI integration fixture: real API routes and JSONL, mocked Azure services."""

import argparse
import json
from contextlib import asynccontextmanager
from pathlib import Path
from threading import BoundedSemaphore
from types import SimpleNamespace
from unittest.mock import Mock

import httpx
import uvicorn
from opentelemetry.trace import NoOpTracerProvider

from app.feedback import FeedbackSettings, FeedbackStore
from app.main import create_app
from app.rag import RagService, RagSettings
from tests.test_api import completion
from tests.test_rag import CHUNK, GENERATED_ANSWER


def fixture_app(path: Path):
    @asynccontextmanager
    async def lifespan(app):
        app.state.api_auth = None
        app.state.completion_slot = BoundedSemaphore(1)
        credential = Mock()
        sdk = Mock()
        sdk.embeddings.create.return_value = SimpleNamespace(
            data=[SimpleNamespace(embedding=[0.1, 0.2])],
            usage=SimpleNamespace(prompt_tokens=5),
        )
        response = completion()
        response.choices[0].message.content = json.dumps(GENERATED_ANSWER)
        sdk.chat.completions.create.return_value = response
        with httpx.Client(transport=httpx.MockTransport(
            lambda request: httpx.Response(200, json={"value": [CHUNK]})
        )) as http:
            app.state.rag = RagService(
                RagSettings("https://example.search.windows.net", "index", "hybrid", 5, "embed", 2),
                credential, http, sdk, "gpt-4.1-mini",
                NoOpTracerProvider().get_tracer("fixture"),
            )
            app.state.feedback = FeedbackStore(FeedbackSettings(None, path), credential, http)
            yield
    app = create_app()
    app.router.lifespan_context = lifespan
    return app


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--feedback-path", type=Path, required=True)
    parser.add_argument("--port", type=int, default=18765)
    args = parser.parse_args()
    uvicorn.run(fixture_app(args.feedback_path), host="127.0.0.1", port=args.port)
