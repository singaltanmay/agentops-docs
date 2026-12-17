import unittest
from unittest.mock import patch

from ingestion.score_recall import score


class ScoreRecallTests(unittest.TestCase):
    def test_score_uses_acceptable_chunk_ids(self):
        probes = [
            {
                "id": "p1",
                "category": "factoid",
                "question": "q1",
                "expected_chunk_id": "c-main",
                "acceptable_chunk_ids": ["c-alt"],
                "expected_parent_doc_id": "doc1",
                "expected_section_path": ["A"],
            }
        ]
        vectors = [[0.1] * 1536]

        with patch(
            "ingestion.score_recall.search_request",
            return_value={"value": [{"chunk_id": "c-alt", "parent_doc_id": "docX", "section_path": ["B"]}]},
        ):
            summary, details = score(probes, vectors, "https://search", "token", "idx")

        self.assertEqual(summary["recall_at_5"], 1.0)
        self.assertEqual(summary["recall_at_10"], 1.0)
        self.assertTrue(details[0]["hit_at_5"])
        self.assertIn("c-alt", details[0]["acceptable_chunk_ids"])

    def test_score_falls_back_to_parent_path_match(self):
        probes = [
            {
                "id": "p2",
                "category": "how-to",
                "question": "q2",
                "expected_chunk_id": "missing",
                "expected_parent_doc_id": "doc2",
                "expected_section_path": ["Top", "Leaf"],
            }
        ]
        vectors = [[0.2] * 1536]
        result = {
            "value": [
                {"chunk_id": "x1", "parent_doc_id": "doc2", "section_path": ["Top", "Leaf"]},
                {"chunk_id": "x2", "parent_doc_id": "doc9", "section_path": ["Other"]},
            ]
        }
        with patch("ingestion.score_recall.search_request", return_value=result):
            summary, details = score(probes, vectors, "https://search", "token", "idx")

        self.assertEqual(summary["recall_at_5"], 1.0)
        self.assertEqual(summary["recall_at_10"], 1.0)
        self.assertTrue(details[0]["hit_at_10"])


if __name__ == "__main__":
    unittest.main()
