import logging
import os
from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

logger = logging.getLogger("agentops.api")
bearer = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class AuthConfig:
    client_id: str
    tenant_id: str
    allowed_user_id: str

    @classmethod
    def from_env(cls) -> "AuthConfig | None":
        names = ("API_AUTH_CLIENT_ID", "API_AUTH_TENANT_ID", "API_AUTH_ALLOWED_USER_ID")
        if not any(name in os.environ for name in names):
            return None
        values = {}
        for name in names:
            try:
                values[name] = str(UUID(os.environ.get(name, "")))
            except ValueError:
                raise ValueError(f"{name} must be a UUID when API authentication is enabled.") from None
        return cls(
            values["API_AUTH_CLIENT_ID"], values["API_AUTH_TENANT_ID"],
            values["API_AUTH_ALLOWED_USER_ID"],
        )


class ApiAuth:
    def __init__(self, config: AuthConfig):
        self.config = config
        self.keys = jwt.PyJWKClient(
            f"https://login.microsoftonline.com/{config.tenant_id}/discovery/v2.0/keys",
            timeout=5,
        )

    def verify(self, token: str) -> None:
        try:
            key = self.keys.get_signing_key_from_jwt(token)
            claims = jwt.decode(
                token, key.key, algorithms=["RS256"], audience=self.config.client_id,
                issuer=f"https://login.microsoftonline.com/{self.config.tenant_id}/v2.0",
                options={"require": ["exp", "iat", "aud", "iss", "oid", "tid", "scp"]},
            )
        except jwt.PyJWKClientConnectionError:
            logger.error("API signing-key discovery unavailable.")
            raise HTTPException(503, "API authentication temporarily unavailable.") from None
        except (jwt.InvalidTokenError, jwt.PyJWKClientError) as error:
            logger.warning("API JWT validation failed: %s.", type(error).__name__)
            raise HTTPException(
                401, "Invalid or expired API token.", headers={"WWW-Authenticate": "Bearer"}
            ) from None
        scope = claims["scp"]
        if (
            claims["tid"] != self.config.tenant_id
            or claims["oid"] != self.config.allowed_user_id
            or not isinstance(scope, str)
            or "access_as_user" not in scope.split()
        ):
            logger.warning("API token does not authorize this caller.")
            raise HTTPException(403, "This caller is not authorized for the API.")


def authorize(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> None:
    auth: ApiAuth | None = request.app.state.api_auth
    if auth is None:
        return
    if credentials is None:
        raise HTTPException(
            401, "An Entra API bearer token is required.", headers={"WWW-Authenticate": "Bearer"}
        )
    auth.verify(credentials.credentials)
