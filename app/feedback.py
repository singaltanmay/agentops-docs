import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path
from typing import Annotated, Literal
from uuid import UUID, uuid4

import httpx
from azure.core.credentials import TokenCredential
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from app.rag import validate_service_endpoint


class Feedback(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    request_id: Annotated[str, StringConstraints(min_length=36, max_length=36)]
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
    answer: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=12000)]
    chunk_ids: list[Annotated[str, StringConstraints(min_length=1, max_length=1000)]] = Field(
        max_length=10,
    )
    label: Literal["correct", "partial", "wrong"]
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]

    @field_validator("request_id")
    @classmethod
    def valid_request_id(cls, value: str) -> str:
        return str(UUID(value))


@dataclass(frozen=True)
class FeedbackSettings:
    endpoint: str | None
    path: Path | None

    @classmethod
    def from_env(cls) -> "FeedbackSettings | None":
        endpoint = os.getenv("FEEDBACK_STORAGE_ENDPOINT")
        path = os.getenv("FEEDBACK_JSONL_PATH")
        if endpoint is None and path is None:
            return None
        if bool(endpoint) == bool(path) or endpoint == "" or path == "":
            raise ValueError("Configure exactly one nonempty feedback storage endpoint or JSONL path.")
        if path and os.getenv("AZURE_TOKEN_CREDENTIALS") != "AzureCliCredential":
            raise ValueError("Local feedback files are permitted only in explicit CLI development mode.")
        return cls(
            validate_service_endpoint(endpoint, ".blob.core.windows.net") if endpoint else None,
            Path(path) if path else None,
        )


class FeedbackStore:
    def __init__(self, settings: FeedbackSettings, credential: TokenCredential, http: httpx.Client):
        self.settings = settings
        self.credential = credential
        self.http = http

    def save(self, feedback: Feedback) -> str:
        identifier = str(uuid4())
        now = datetime.now(timezone.utc)
        record = {
            **feedback.model_dump(), "feedback_id": identifier,
            "timestamp": now.isoformat(),
        }
        data = (json.dumps(record, ensure_ascii=True) + "\n").encode()
        if self.settings.path:
            with self.settings.path.open("ab") as output:
                output.write(data)
                output.flush()
                os.fsync(output.fileno())
        else:
            token = self.credential.get_token("https://storage.azure.com/.default").token
            response = self.http.put(
                f"{self.settings.endpoint}/feedback/{now:%Y/%m/%d}/{identifier}.jsonl",
                content=data,
                headers={
                    "Authorization": f"Bearer {token}", "x-ms-version": "2023-11-03",
                    "x-ms-date": format_datetime(now, usegmt=True),
                    "x-ms-blob-type": "BlockBlob", "If-None-Match": "*",
                    "Content-Type": "application/x-ndjson",
                },
            )
            response.raise_for_status()
        return identifier
