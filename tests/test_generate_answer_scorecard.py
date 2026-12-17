import unittest
from unittest.mock import patch

from ingestion.generate_answer_scorecard import (
    generate_scorecard,
    select_handscore_probes,
)


def make_probe(probe_id: str, category: str) -> dict:
    return {
        "id": probe_id,
        "category": category,
        "question": f"Question {probe_id}",
        "source_page": "https://example.test/source",
        "expected_chunk_id": "expected",
        "expected_parent_doc_id": "parent",
        "expected_section_path": ["section"],
    }


class GenerateAnswerScorecardTests(unittest.TestCase):
    def test_select_handscore_probes_preserves_category_proportions(self):
        probes = []
        for category, count in (("factoid", 24), ("how_to", 16), ("config_yaml", 12), ("troubleshooting", 8)):
            probes.extend(make_probe(f"{category}-{i}", category) for i in range(count))

        selected = select_handscore_probes(probes, count=30, seed=10)

        self.assertEqual(len(selected), 30)
        self.assertEqual(
            {category: sum(item["category"] == category for item in selected) for category in
             ("factoid", "how_to", "config_yaml", "troubleshooting")},
            {"factoid": 12, "how_to": 8, "config_yaml": 6, "troubleshooting": 4},
        )
        self.assertEqual(
            [item["id"] for item in selected],
            [item["id"] for item in select_handscore_probes(probes, count=30, seed=10)],
        )

    def test_scorecard_blinds_modes_and_keeps_answer_key_separate(self):
        probes = [make_probe(f"p{i}", "factoid") for i in range(30)]
        search_result = {
            "value": [
                {
                    "chunk_id": "context",
                    "title": "Title",
                    "content": "Relevant context",
                    "source_url": "https://example.test/context",
                }
            ]
        }
        with (
            patch("ingestion.generate_answer_scorecard.search_request", return_value=search_result),
            patch(
                "ingestion.generate_answer_scorecard.generate_answer",
                return_value={
                    "answer": "Answer [context]",
                    "model": "gpt-4.1-mini",
                    "prompt_tokens": 100,
                    "completion_tokens": 20,
                },
            ),
        ):
            scorecard, key_and_report = generate_scorecard(
                probes,
                "https://search",
                "token",
                "index",
                openai_client=None,
                chat_deployment="gpt-4.1-mini",
                query_vectors=[[0.1] * 1536 for _ in probes],
                modes=["hybrid", "semantic"],
            )

        self.assertEqual(len(scorecard), 60)
        self.assertTrue(all("mode" not in row for row in scorecard))
        self.assertEqual(len(key_and_report["answer_key"]), 60)
        self.assertEqual(key_and_report["report"]["prompt_tokens"], 6000)
        self.assertEqual(key_and_report["report"]["estimated_chat_cost_usd"], 0.00432)


if __name__ == "__main__":
    unittest.main()
