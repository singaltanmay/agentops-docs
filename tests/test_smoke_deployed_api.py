import io
import json
import os
import unittest
from contextlib import redirect_stdout, redirect_stderr
from unittest.mock import patch
from urllib.error import HTTPError

from evals import smoke_deployed_api as smoke


URL = "https://example.centralindia.azurecontainerapps.io"


class Response(io.BytesIO):
    def __init__(self, value):
        super().__init__(json.dumps(value).encode())
        self.status = 200


def completion():
    return {
        "text": "A pod groups containers.",
        "model": "gpt-4.1-mini-2025-04-14",
        "finish_reason": "stop",
        "usage": {"prompt_tokens": 57, "completion_tokens": 5, "total_tokens": 62},
        "latency_ms": 100,
    }


class DeployedSmokeTests(unittest.TestCase):
    def run_authenticated(self, token, responses):
        output = io.StringIO()
        with (
            patch("sys.argv", ["smoke", "--url", URL, "--wait-seconds", "0", "--bearer-stdin"]),
            patch("sys.stdin", io.StringIO(token)),
            patch.dict(os.environ, {"AZURE_CLIENT_ID": "must-not-be-used"}, clear=True),
            patch.object(smoke.time, "sleep"),
            patch.object(smoke, "urlopen", side_effect=responses) as requests,
            redirect_stdout(output),
            redirect_stderr(io.StringIO()),
        ):
            smoke.main()
            self.assertEqual(dict(os.environ), {})
        return requests.call_args_list, output.getvalue()

    def test_api_bearer_only_and_public_rejections_without_echoing_token(self):
        responses = [
            Response(completion()), Response(completion()), Response({"status": "ok"}),
            HTTPError(URL, 401, "Unauthorized", {"WWW-Authenticate": "Bearer"}, io.BytesIO()),
            HTTPError(URL, 401, "Unauthorized", {"WWW-Authenticate": "Bearer"}, io.BytesIO()),
        ]
        calls, output = self.run_authenticated("private-api-token\n", responses)
        self.assertEqual(len(calls), 5)
        for call in calls[:2]:
            self.assertEqual(call.args[0].get_header("Authorization"), "Bearer private-api-token")
        self.assertEqual(calls[2].args[0], URL + "/health")
        self.assertIsNone(calls[3].args[0].get_header("Authorization"))
        self.assertEqual(calls[4].args[0].get_header("Authorization"), "Bearer not-a-jwt")
        self.assertNotIn("private-api-token", output)
        self.assertIn('"check": "first_request"', output)
        self.assertIn('"check": "warm_repeat"', output)
        self.assertIn("PASS: authenticated", output)

    def test_empty_or_oversized_input_fails_without_network_calls(self):
        for token in ("", " " * 3, "a" * 16385):
            with self.subTest(length=len(token)), self.assertRaises(SystemExit):
                self.run_authenticated(token, [])

    def test_unexpected_authorization_success_is_not_a_passing_smoke(self):
        with self.assertRaisesRegex(ValueError, "Unauthorized caller unexpectedly"):
            self.run_authenticated(
                "private-api-token",
                [Response(completion()), Response(completion()), Response({"status": "ok"}), Response(completion())],
            )

    def test_invalid_completion_shape_fails_explicitly(self):
        with self.assertRaisesRegex(ValueError, "response shape"):
            self.run_authenticated("private-api-token", [Response({"text": "incomplete"})])


if __name__ == "__main__":
    unittest.main()
