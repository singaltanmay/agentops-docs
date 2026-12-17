import logging
import os
from collections.abc import AsyncIterator
from contextlib import ExitStack, asynccontextmanager, contextmanager
from dataclasses import dataclass
from threading import BoundedSemaphore
from time import perf_counter
from typing import Annotated
from uuid import uuid4

import httpx
from azure.core.exceptions import ClientAuthenticationError
from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from azure.monitor.opentelemetry.exporter import AzureMonitorTraceExporter
from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from openai import APIConnectionError, APIStatusError, APITimeoutError, AzureOpenAI
from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.azure_openai import validate_endpoint
from app.auth import ApiAuth, AuthConfig, authorize
from app.feedback import Feedback, FeedbackSettings, FeedbackStore
from app.rag import Answer, Chunk, RagService, RagSettings

logger = logging.getLogger("agentops.api")
SYSTEM_PROMPT = (
    "You are the AgentOps Workbench assistant. "
    "Answer clearly and briefly in at most 60 words. "
    "Do not claim to have searched a document corpus; retrieval is not connected yet."
)


@dataclass(frozen=True)
class Settings:
    endpoint: str
    deployment: str
    client_id: str | None

    @classmethod
    def from_env(cls) -> "Settings":
        endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
        if not endpoint:
            raise ValueError("AZURE_OPENAI_ENDPOINT is required.")
        mode = os.getenv("AZURE_TOKEN_CREDENTIALS")
        if mode not in ("AzureCliCredential", "ManagedIdentityCredential"):
            raise ValueError(
                "Set AZURE_TOKEN_CREDENTIALS to AzureCliCredential locally "
                "or ManagedIdentityCredential in Azure."
            )
        client_id = os.getenv("AZURE_CLIENT_ID")
        if mode == "ManagedIdentityCredential" and not client_id:
            raise ValueError("AZURE_CLIENT_ID must select the attached user-assigned identity.")
        deployment = os.getenv("AZURE_OPENAI_CHAT_DEPLOYMENT", "gpt-4.1-mini")
        if not deployment.strip():
            raise ValueError("AZURE_OPENAI_CHAT_DEPLOYMENT must not be empty.")
        return cls(validate_endpoint(endpoint), deployment, client_id)


class CompletionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    prompt: Annotated[
        str, StringConstraints(strict=True, strip_whitespace=True, min_length=1, max_length=2000)
    ]


class TokenUsage(BaseModel):
    prompt_tokens: int = Field(ge=0)
    completion_tokens: int = Field(ge=0)
    total_tokens: int = Field(ge=0)
    cached_tokens: int | None = Field(ge=0)


class CompletionResponse(BaseModel):
    text: str
    model: str
    finish_reason: str
    usage: TokenUsage
    latency_ms: int = Field(ge=0)


class AskRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: Annotated[
        str, StringConstraints(strict=True, strip_whitespace=True, min_length=1, max_length=2000)
    ]


@contextmanager
def rag_operation(request: Request):
    slot: BoundedSemaphore = request.app.state.completion_slot
    if not slot.acquire(blocking=False):
        raise HTTPException(429, "A request is already running.", headers={"Retry-After": "1"})
    try:
        yield
    except ClientAuthenticationError:
        logger.error("RAG Azure credential authentication failed.")
        raise HTTPException(503, "Azure authentication unavailable.") from None
    except (APITimeoutError, httpx.TimeoutException):
        logger.error("RAG upstream request timed out.")
        raise HTTPException(504, "An upstream service timed out.") from None
    except (APIConnectionError, httpx.RequestError):
        logger.error("RAG upstream connection failed.")
        raise HTTPException(502, "An upstream service connection failed.") from None
    except (APIStatusError, httpx.HTTPStatusError) as error:
        status = error.status_code if isinstance(error, APIStatusError) else error.response.status_code
        logger.error("RAG upstream returned HTTP %d.", status)
        raise HTTPException(
            503 if status in (401, 403, 429) else 502, "An upstream service rejected the request."
        ) from None
    except ValueError:
        logger.error("RAG response validation failed.")
        raise HTTPException(502, "Invalid upstream response or citation evidence.") from None
    except OSError:
        logger.error("Feedback persistence failed.")
        raise HTTPException(503, "Feedback storage unavailable.") from None
    finally:
        slot.release()


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    settings = Settings.from_env()
    rag_settings = RagSettings.from_env()
    feedback_settings = FeedbackSettings.from_env()
    auth_config = AuthConfig.from_env()
    application.state.api_auth = ApiAuth(auth_config) if auth_config else None
    with DefaultAzureCredential(
        managed_identity_client_id=settings.client_id, require_envvar=True
    ) as credential, ExitStack() as cleanup:
        tracer_provider: TracerProvider | None = application.state.tracer_provider
        if tracer_provider is not None:
            cleanup.callback(tracer_provider.shutdown)
            exporter = AzureMonitorTraceExporter(
                connection_string=application.state.telemetry_connection_string,
                credential=credential,
                tracer_provider=tracer_provider,
                disable_offline_storage=True,
            )
            tracer_provider.add_span_processor(BatchSpanProcessor(exporter))
        token_provider = get_bearer_token_provider(
            credential, "https://cognitiveservices.azure.com/.default"
        )
        with AzureOpenAI(
            azure_endpoint=settings.endpoint,
            api_version="2024-10-21",
            azure_ad_token_provider=token_provider,
            timeout=30.0,
            max_retries=0,
        ) as client:
            application.state.openai_client = client
            application.state.settings = settings
            application.state.completion_slot = BoundedSemaphore(1)
            http = cleanup.enter_context(httpx.Client(timeout=30.0, follow_redirects=False))
            tracer = (
                tracer_provider.get_tracer("agentops.rag")
                if tracer_provider is not None else trace.get_tracer("agentops.rag")
            )
            application.state.rag = (
                RagService(rag_settings, credential, http, client, settings.deployment, tracer)
                if rag_settings else None
            )
            application.state.feedback = (
                FeedbackStore(feedback_settings, credential, http) if feedback_settings else None
            )
            yield


def create_app() -> FastAPI:
    connection_string = os.getenv("APPLICATIONINSIGHTS_CONNECTION_STRING")
    if connection_string is not None and not connection_string.strip():
        raise ValueError("APPLICATIONINSIGHTS_CONNECTION_STRING must not be empty when set.")
    provider = (
        TracerProvider(resource=Resource.create({"service.name": "agentops-api"}))
        if connection_string else None
    )
    application = FastAPI(
        title="AgentOps Workbench", lifespan=lifespan,
        telemetry={
            "tracer_provider": provider,
            "tracing": provider is not None,
            "metrics": False,
            "logs": False,
            "operation_spans": False,
            "auto_configure": False,
            "exclude": lambda scope: scope.get("path") == "/health",
        },
    )
    application.state.tracer_provider = provider
    application.state.telemetry_connection_string = connection_string

    @application.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @application.post("/ask", response_model=Answer, dependencies=[Depends(authorize)])
    def ask(payload: AskRequest, request: Request, response: Response) -> Answer:
        service: RagService | None = request.app.state.rag
        if service is None:
            raise HTTPException(503, "RAG is not configured.")
        request_id = str(uuid4())
        span = trace.get_current_span()
        span.set_attribute("agentops.request_id", request_id)
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Trace-ID"] = format(span.get_span_context().trace_id, "032x")
        with rag_operation(request):
            result = service.ask(payload.question)
        span.set_attributes({
            "rag.answerable": result.answerable, "rag.citation_count": len(result.citations),
        })
        return result

    @application.get("/chunks", response_model=Chunk, dependencies=[Depends(authorize)])
    def get_chunk(
        request: Request, chunk_id: Annotated[str, Query(min_length=1, max_length=1000)],
    ) -> Chunk:
        service: RagService | None = request.app.state.rag
        if service is None:
            raise HTTPException(503, "RAG is not configured.")
        with rag_operation(request):
            chunk = service.get_chunk(chunk_id)
        if chunk is None:
            raise HTTPException(404, "Chunk not found.")
        return chunk

    @application.post("/feedback", status_code=201, dependencies=[Depends(authorize)])
    def feedback(payload: Feedback, request: Request) -> dict[str, str]:
        store: FeedbackStore | None = request.app.state.feedback
        if store is None:
            raise HTTPException(503, "Feedback persistence is not configured.")
        with rag_operation(request):
            identifier = store.save(payload)
        return {"feedback_id": identifier}

    @application.post(
        "/complete", response_model=CompletionResponse, dependencies=[Depends(authorize)]
    )
    def complete(payload: CompletionRequest, request: Request) -> CompletionResponse:
        client: AzureOpenAI = request.app.state.openai_client
        settings: Settings = request.app.state.settings
        slot: BoundedSemaphore = request.app.state.completion_slot
        if not slot.acquire(blocking=False):
            raise HTTPException(
                429, "One completion is already running. Retry shortly.", headers={"Retry-After": "1"}
            )
        start = perf_counter()
        try:
            response = client.chat.completions.create(
                model=settings.deployment,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": payload.prompt},
                ],
                max_tokens=128,
                temperature=0,
            )
            if len(response.choices) != 1 or response.usage is None:
                logger.error("Azure OpenAI returned an invalid completion envelope.")
                raise HTTPException(502, "Azure OpenAI returned an invalid completion response.")
            choice = response.choices[0]
            if choice.finish_reason == "content_filter":
                logger.warning("Azure OpenAI filtered the completion.")
                raise HTTPException(422, "Azure OpenAI declined this completion.")
            if not choice.message.content or not choice.message.content.strip():
                logger.error("Azure OpenAI returned no completion text.")
                raise HTTPException(502, "Azure OpenAI returned no completion text.")
            usage = response.usage
            details = usage.prompt_tokens_details
            result = CompletionResponse(
                text=choice.message.content,
                model=response.model,
                finish_reason=choice.finish_reason,
                usage=TokenUsage(
                    prompt_tokens=usage.prompt_tokens,
                    completion_tokens=usage.completion_tokens,
                    total_tokens=usage.total_tokens,
                    cached_tokens=details.cached_tokens if details else None,
                ),
                latency_ms=round((perf_counter() - start) * 1000),
            )
            trace.get_current_span().set_attributes({
                "gen_ai.provider.name": "azure.ai.openai",
                "gen_ai.operation.name": "chat",
                "gen_ai.request.model": settings.deployment,
                "gen_ai.response.model": result.model,
                "gen_ai.usage.input_tokens": usage.prompt_tokens,
                "gen_ai.usage.output_tokens": usage.completion_tokens,
                "agentops.model_latency_ms": result.latency_ms,
            })
            logger.info(
                "Completion succeeded: latency_ms=%d prompt_tokens=%d completion_tokens=%d",
                result.latency_ms, usage.prompt_tokens, usage.completion_tokens,
            )
            return result
        except ClientAuthenticationError:
            logger.error("Azure credential authentication failed.")
            raise HTTPException(503, "Azure authentication unavailable. Check identity and RBAC.") from None
        except APITimeoutError:
            logger.error("Azure OpenAI request timed out.")
            raise HTTPException(504, "Azure OpenAI request timed out.") from None
        except APIConnectionError:
            logger.error("Azure OpenAI connection failed.")
            raise HTTPException(502, "Azure OpenAI connection failed.") from None
        except APIStatusError as error:
            logger.error("Azure OpenAI returned HTTP %d.", error.status_code)
            status = 503 if error.status_code in (401, 403, 429) else 502
            if error.status_code == 400:
                status = 422
            raise HTTPException(status, "Azure OpenAI rejected the request. Check server logs.") from None
        finally:
            slot.release()

    return application


app = create_app()
