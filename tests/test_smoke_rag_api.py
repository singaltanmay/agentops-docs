import unittest

import httpx

from evals.smoke_rag_api import run_smoke
from tests.test_rag import ANSWER, CHUNK


class RagSmokeTests(unittest.TestCase):
    def client(self, *, broken_citation=False, wrong_refusal=False):
        def handle(request):
            if request.url.path == "/chunks":
                return httpx.Response(200, json={
                    **CHUNK, "chunk_id": "wrong-id" if broken_citation else CHUNK["chunk_id"],
                })
            import json
            question = json.loads(request.content)["question"]
            answer = ANSWER if question.startswith("answerable") or wrong_refusal else {
                "answer": "Not supported by the documentation.", "answerable": False, "citations": [],
            }
            return httpx.Response(200, json=answer, headers={
                "X-Request-ID": "00000000-0000-0000-0000-000000000001",
                "X-Trace-ID": "1" * 32,
            })
        return httpx.Client(transport=httpx.MockTransport(handle))

    def test_checkpoint_counts_resolutions_and_refusals(self):
        with self.client() as http:
            report = run_smoke(
                http, "http://localhost", "token",
                [{"question": f"answerable-{i}"} for i in range(10)], 15, require_traces=True,
            )
        self.assertTrue(report["passed"])
        self.assertEqual(report["correct_refusals"], 5)
        self.assertEqual(sum(row["citations_resolved"] for row in report["checks"]), 10)

    def test_bad_citation_or_refusal_regression_cannot_pass(self):
        probes = [{"question": "answerable"}] * 3
        with self.client(broken_citation=True) as http:
            with self.assertRaisesRegex(ValueError, "Citation"):
                run_smoke(http, "http://localhost", "token", probes, 5)
        with self.client(wrong_refusal=True) as http:
            self.assertFalse(run_smoke(http, "http://localhost", "token", probes, 5)["passed"])


if __name__ == "__main__":
    unittest.main()
