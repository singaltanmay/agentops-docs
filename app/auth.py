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
    smoke_client_id: str | None = None
    smoke_principal_id: str | None = None

    @classmethod
    def from_env(cls) -> "AuthConfig | None":
        names = ("API_AUTH_CLIENT_ID", "API_AUTH_TENANT_ID", "API_AUTH_ALLOWED_USER_ID")
        smoke_names = ("API_AUTH_SMOKE_CLIENT_ID", "API_AUTH_SMOKE_PRINCIPAL_ID")
        if not any(name in os.environ for name in (*names, *smoke_names)):
            return None
        values = {}
        for name in names:
            try:
                values[name] = str(UUID(os.environ.get(name, "")))
            except ValueError:
                raise ValueError(f"{name} must be a UUID when API authentication is enabled.") from None
        smoke = {}
        if any(name in os.environ for name in smoke_names):
            for name in smoke_names:
                try:
                    smoke[name] = str(UUID(os.environ.get(name, "")))
                except ValueError:
                    raise ValueError(f"{name} must be a UUID when CI smoke access is enabled.") from None
        return cls(
            values["API_AUTH_CLIENT_ID"], values["API_AUTH_TENANT_ID"],
            values["API_AUTH_ALLOWED_USER_ID"],
            smoke.get("API_AUTH_SMOKE_CLIENT_ID"), smoke.get("API_AUTH_SMOKE_PRINCIPAL_ID"),
        )


class ApiAuth:
    def __init__(self, config: AuthConfig):
        self.config = config
        self.keys = jwt.PyJWKClient(
            f"https://login.microsoftonline.com/{config.tenant_id}/discovery/v2.0/keys",
            timeout=5,
        )

    def verify(self, token: str, *, allow_smoke: bool = False) -> None:
        try:
            key = self.keys.get_signing_key_from_jwt(token)
            claims = jwt.decode(
                token, key.key, algorithms=["RS256"], audience=self.config.client_id,
                issuer=f"https://login.microsoftonline.com/{self.config.tenant_id}/v2.0",
                options={"require": ["exp", "iat", "aud", "iss", "oid", "tid"]},
            )
        except jwt.PyJWKClientConnectionError:
            logger.error("API signing-key discovery unavailable.")
            raise HTTPException(503, "API authentication temporarily unavailable.") from None
        except (jwt.InvalidTokenError, jwt.PyJWKClientError) as error:
            logger.warning("API JWT validation failed: %s.", type(error).__name__)
            raise HTTPException(
                401, "Invalid or expired API token.", headers={"WWW-Authenticate": "Bearer"}
            ) from None
        scope = claims.get("scp")
        user_allowed = (
            claims["oid"] == self.config.allowed_user_id and isinstance(scope, str)
            and "access_as_user" in scope.split()
        )
        roles = claims.get("roles")
        smoke_allowed = (
            allow_smoke and self.config.smoke_client_id is not None
            and self.config.smoke_principal_id is not None
            and claims.get("azp") == self.config.smoke_client_id
            and claims["oid"] == self.config.smoke_principal_id
            and isinstance(roles, list) and "SmokeTest.Run" in roles
            and scope is None
        )
        if claims["tid"] != self.config.tenant_id or not (user_allowed or smoke_allowed):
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
    auth.verify(
        credentials.credentials,
        allow_smoke=request.url.path in ("/ask", "/chunks"),
    )
