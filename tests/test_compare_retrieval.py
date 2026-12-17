import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ingestion.compare_retrieval import (
    build_search_payload,
    compare_modes,
    summarize_mode,
    validate_probe_targets,
)


class CompareRetrievalTests(unittest.TestCase):
    def test_builds_vector_bm25_and_hybrid_payloads(self):
        vector = [0.1, 0.2]

        vector_payload = build_search_payload("vector", "question", vector)
        bm25_payload = build_search_payload("bm25", "question", vector)
        hybrid_payload = build_search_payload("hybrid", "question", vector)

        self.assertIn("vectorQueries", vector_payload)
        self.assertNotIn("search", vector_payload)
        self.assertEqual(bm25_payload["search"], "question")
        self.assertNotIn("vectorQueries", bm25_payload)
        self.assertEqual(hybrid_payload["search"], "question")
        self.assertIn("vectorQueries", hybrid_payload)

    def test_semantic_payload_names_semantic_configuration(self):
        payload = build_search_payload(
            "semantic", "question", [0.1], semantic_configuration="semantic-v1"
        )

        self.assertEqual(payload["queryType"], "semantic")
        self.assertEqual(payload["semanticConfiguration"], "semantic-v1")
        self.assertIn("vectorQueries", payload)
        self.assertIn("search", payload)
        self.assertEqual(payload["vectorQueries"][0]["k"], 50)
        self.assertEqual(payload["semanticErrorHandling"], "fail")

    def test_validate_probe_targets_rejects_missing_chunk(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "chunks.jsonl"
            path.write_text(json.dumps({"chunk_id": "present"}) + "\n", encoding="utf-8")
            probes = [{"id": "p1", "expected_chunk_id": "missing"}]

            with self.assertRaisesRegex(ValueError, "p1"):
                validate_probe_targets(probes, path)

    def test_summarize_mode_reports_overall_and_category_recall(self):
        summary = summarize_mode(
            [
                {"category": "yaml", "hit_at_10": True, "latency_ms": 10},
                {"category": "yaml", "hit_at_10": False, "latency_ms": 20},
                {"category": "how_to", "hit_at_10": True, "latency_ms": 30},
            ]
        )

        self.assertEqual(summary["rows"], 3)
        self.assertEqual(summary["recall_at_10"], 0.6667)
        self.assertEqual(summary["p50_latency_ms"], 20)
        self.assertEqual(summary["by_category"]["yaml"]["recall_at_10"], 0.5)

    def test_compare_modes_runs_same_probes_for_each_mode(self):
        probes = [
            {
                "id": "p1",
                "category": "how_to",
                "question": "question",
                "expected_chunk_id": "c1",
                "expected_parent_doc_id": "d1",
                "expected_section_path": ["section"],
            }
        ]
        response = {"value": [{"chunk_id": "c1"}]}

        with patch("ingestion.compare_retrieval.search_request", return_value=response) as request:
            summary, details = compare_modes(
                probes,
                [[0.1]],
                "https://search",
                "token",
                "index",
                ["vector", "bm25", "hybrid"],
            )

        self.assertEqual(request.call_count, 3)
        self.assertEqual(set(summary), {"vector", "bm25", "hybrid"})
        self.assertEqual(len(details), 3)
        self.assertTrue(all(item["hit_at_10"] for item in details))


if __name__ == "__main__":
    unittest.main()
