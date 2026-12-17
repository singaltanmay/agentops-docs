import json
import tempfile
import unittest
from pathlib import Path

from ingestion.chunk_corpus import (
    ChunkConfig,
    chunk_fixed,
    chunk_heading_aware,
    has_mid_fence_cut,
    run_chunk_experiment,
    run_config,
)


class ChunkCorpusTests(unittest.TestCase):
    def test_heading_chunking_keeps_fences_and_stable_counts(self):
        text = (
            "Intro paragraph.\n\n## Setup\nA section.\n\n```yaml\nkind: Pod\nmetadata:\n  name: demo\n```\n\n"
            "## Verify\nkubectl get pods\n"
        )
        chunks = chunk_heading_aware(text, 15)
        self.assertGreaterEqual(len(chunks), 2)
        self.assertTrue(any("```yaml" in chunk for chunk in chunks))
        self.assertTrue(all(not has_mid_fence_cut(chunk) for chunk in chunks))
        self.assertEqual(chunks, chunk_heading_aware(text, 15))

    def test_fixed_chunking_can_cut_code_and_overlap(self):
        text = "```\n0123456789\n0123456789\n```\n"
        chunks = chunk_fixed(text, max_chars=12, overlap_chars=2)
        self.assertGreater(len(chunks), 1)
        self.assertTrue(any(has_mid_fence_cut(chunk) for chunk in chunks))
        with self.assertRaises(ValueError):
            chunk_fixed("x", max_chars=10, overlap_chars=10)

    def test_experiment_writes_four_configs_and_is_deterministic(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            parsed = root / "parsed.jsonl"
            parsed.write_text(
                "\n".join(
                    [
                        json.dumps(
                            {
                                "id": "a#s0000",
                                "title": "Doc A",
                                "section_path": ["Top"],
                                "source_url": "https://example/a",
                                "version": "release-1.36",
                                "body": "One\n\nTwo\n\n```yaml\nkind: Pod\n```\n",
                                "has_code": True,
                                "has_yaml": True,
                            }
                        ),
                        json.dumps(
                            {
                                "id": "b#s0001",
                                "title": "Doc B",
                                "section_path": ["Top", "Leaf"],
                                "source_url": "https://example/b",
                                "version": "release-1.36",
                                "body": "Three " * 400,
                                "has_code": False,
                                "has_yaml": False,
                            }
                        ),
                    ]
                )
                + "\n",
                encoding="utf-8",
            )
            output_dir = root / "chunks"
            experiment = root / "experiment.json"
            first = run_chunk_experiment(parsed, output_dir, experiment)
            second = run_chunk_experiment(parsed, output_dir, experiment)
            self.assertEqual(first, second)
            self.assertEqual(len(first["configs"]), 4)
            self.assertTrue(all(item["count"] > 0 for item in first["artifacts"].values()))

    def test_run_config_outputs_expected_shape(self):
        config = ChunkConfig(name="fixed", mode="fixed", max_chars=20, overlap_chars=0)
        chunks, stats = run_config(
            [
                {
                    "id": "doc#s0001",
                    "title": "T",
                    "section_path": ["A"],
                    "source_url": "https://example",
                    "version": "release-1.36",
                    "body": "abcdefghij" * 4,
                    "has_yaml": False,
                }
            ],
            config,
        )
        self.assertGreaterEqual(len(chunks), 2)
        self.assertEqual(stats["config"], "fixed")
        self.assertIn("pct_mid_code_cut", stats)
        self.assertTrue(chunks[0]["chunk_id"].startswith("doc#s0001#c"))


if __name__ == "__main__":
    unittest.main()
