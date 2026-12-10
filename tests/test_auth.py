import os
import time
import unittest
from contextlib import ExitStack
from unittest.mock import patch

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from app.auth import AuthConfig
from app.main import create_app
from test_api import completion

CLIENT = "22222222-2222-2222-2222-222222222222"
TENANT = "11111111-1111-1111-1111-111111111111"
USER = "33333333-3333-3333-3333-333333333333"


class ApiAuthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        cls.wrong_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(patch.dict(os.environ, {
            "AZURE_OPENAI_ENDPOINT": "https://example.openai.azure.com",
            "AZURE_TOKEN_CREDENTIALS": "AzureCliCredential",
            "API_AUTH_CLIENT_ID": CLIENT,
            "API_AUTH_TENANT_ID": TENANT,
            "API_AUTH_ALLOWED_USER_ID": USER,
        }, clear=True))
        stack.enter_context(patch("app.main.DefaultAzureCredential"))
        self.provider = stack.enter_context(patch("app.main.get_bearer_token_provider"))
        self.sdk = stack.enter_context(patch("app.main.AzureOpenAI"))
        self.create = self.sdk.return_value.__enter__.return_value.chat.completions.create
        self.create.return_value = completion()
        self.keys = stack.enter_context(patch("app.auth.jwt.PyJWKClient"))
        self.keys.return_value.get_signing_key_from_jwt.return_value.key = self.key.public_key()
        self.client = stack.enter_context(TestClient(create_app()))

    def claims(self):
        now = int(time.time())
        return {
            "aud": CLIENT, "iss": f"https://login.microsoftonline.com/{TENANT}/v2.0",
            "iat": now - 1, "exp": now + 300, "oid": USER, "tid": TENANT,
            "scp": "access_as_user",
        }

    def token(self, claims=None, key=None):
        return jwt.encode(
            self.claims() if claims is None else claims,
            self.key if key is None else key, algorithm="RS256", headers={"kid": "test-key"},
        )

    def test_health_is_public_but_missing_bearer_never_calls_model(self):
        self.assertEqual(self.client.get("/health").json(), {"status": "ok"})
        response = self.client.post("/complete", json={"prompt": "hi"})
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.headers["www-authenticate"], "Bearer")
        self.create.assert_not_called()

    def test_valid_signed_scoped_token_uses_server_credential_not_caller_token(self):
        token = self.token()
        response = self.client.post(
            "/complete", json={"prompt": "hi"}, headers={"Authorization": f"Bearer {token}"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(token, response.text)
        self.assertIs(
            self.sdk.call_args.kwargs["azure_ad_token_provider"], self.provider.return_value
        )
        self.assertNotIn(token, str(self.create.call_args))
        self.keys.assert_called_once_with(
            f"https://login.microsoftonline.com/{TENANT}/discovery/v2.0/keys", timeout=5
        )

    def test_rejects_bad_signatures_claims_lifetimes_and_scopes_without_inference(self):
        cases = [
            ("aud", "another-api", 401), ("iss", "https://example.com", 401),
            ("exp", int(time.time()) - 120, 401),
            ("nbf", int(time.time()) + 120, 401),
            ("oid", "another-user", 403), ("tid", "another-tenant", 403),
            ("scp", "another_scope", 403), ("scp", ["access_as_user"], 403),
        ]
        for field, value, status in cases:
            claims = self.claims()
            claims[field] = value
            with self.subTest(field=field), self.assertLogs("agentops.api", level="WARNING"):
                response = self.client.post(
                    "/complete", json={"prompt": "hi"},
                    headers={"Authorization": f"Bearer {self.token(claims)}"},
                )
                self.assertEqual(response.status_code, status)
        for token in [
            self.token(key=self.wrong_key), "malformed-token",
            jwt.encode(self.claims(), None, algorithm="none"),
        ]:
            with self.subTest(signature=token[:10]), self.assertLogs("agentops.api", level="WARNING"):
                self.assertEqual(self.client.post(
                    "/complete", json={"prompt": "hi"},
                    headers={"Authorization": f"Bearer {token}"},
                ).status_code, 401)
        self.create.assert_not_called()

    def test_missing_required_claim_is_not_authenticated(self):
        claims = self.claims()
        del claims["exp"]
        with self.assertLogs("agentops.api", level="WARNING"):
            self.assertEqual(self.client.post(
                "/complete", json={"prompt": "hi"},
                headers={"Authorization": f"Bearer {self.token(claims)}"},
            ).status_code, 401)
        self.create.assert_not_called()

    def test_key_discovery_failure_is_explicit_and_does_not_log_credentials(self):
        self.keys.return_value.get_signing_key_from_jwt.side_effect = (
            jwt.PyJWKClientConnectionError("private diagnostic")
        )
        token = self.token()
        with self.assertLogs("agentops.api", level="ERROR") as logs:
            response = self.client.post(
                "/complete", json={"prompt": "hi"},
                headers={"Authorization": f"Bearer {token}"},
            )
        self.assertEqual(response.status_code, 503)
        self.assertNotIn(token, response.text + " ".join(logs.output))
        self.assertNotIn("private diagnostic", response.text + " ".join(logs.output))
        self.create.assert_not_called()

    def test_auth_configuration_is_optional_but_partial_or_invalid_values_fail_closed(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertIsNone(AuthConfig.from_env())
            os.environ["API_AUTH_TENANT_ID"] = TENANT
            with self.assertRaises(ValueError):
                AuthConfig.from_env()
        for name in ("API_AUTH_CLIENT_ID", "API_AUTH_TENANT_ID", "API_AUTH_ALLOWED_USER_ID"):
            with self.subTest(name=name), patch.dict(os.environ, {name: ""}):
                with self.assertRaises(ValueError):
                    AuthConfig.from_env()


if __name__ == "__main__":
    unittest.main()
