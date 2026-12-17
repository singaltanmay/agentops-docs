import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from ingestion.parse_corpus import parse_manifest_corpus, split_sections
from ingestion.prepare_corpus import build_manifest


class ParseCorpusTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.source = self.root / "source"
        self.source.mkdir()
        subprocess.check_call(["git", "-C", str(self.source), "init", "--quiet"])
        subprocess.check_call(["git", "-C", str(self.source), "checkout", "--quiet", "-b", "release-1.36"])
        subprocess.check_call(
            ["git", "-C", str(self.source), "remote", "add", "origin", "https://github.com/kubernetes/website.git"]
        )
        (self.source / "LICENSE").write_text("Attribution 4.0 International\n", encoding="utf-8")
        for relative, body in {
            "content/en/docs/concepts/_index.md": "---\ntitle: Concepts\n---\n# Concepts\n",
            "content/en/docs/concepts/architecture/pods.md": (
                "---\ntitle: Pod lifecycle\n---\nIntro paragraph\n## Lifecycle\nText\n"
                "```yaml\nkind: Pod\nmetadata:\n  name: demo\n```\n### Details\nMore\n"
            ),
            "content/en/docs/tasks/_index.md": "# Tasks\n",
            "content/en/docs/tasks/run-application/run.md": "# Run\nSteps\n",
        }.items():
            path = self.source / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(body, encoding="utf-8")
        subprocess.check_call(["git", "-C", str(self.source), "add", "."])
        subprocess.check_call(
            [
                "git",
                "-C",
                str(self.source),
                "-c",
                "user.name=Parser Test",
                "-c",
                "user.email=parser@example.invalid",
                "-c",
                "commit.gpgsign=false",
                "commit",
                "--quiet",
                "-m",
                "Fixture",
            ]
        )
        self.commit = subprocess.check_output(
            ["git", "-C", str(self.source), "rev-parse", "HEAD"], text=True
        ).strip()
        self.manifest = self.root / "manifest.json"
        self.parsed = self.root / "parsed.jsonl"
        self.report = self.root / "report.json"
        self.manifest.write_text(
            json.dumps(build_manifest(self.source, "release-1.36", self.commit), indent=2) + "\n",
            encoding="utf-8",
        )

    def test_splitter_preserves_fences_and_breadcrumb_stack(self):
        sections = split_sections(
            "Prelude\n## Top\na\n```yaml\n### not heading\nx\n```\n### Child\nb\n## Next\nc\n"
        )
        self.assertEqual(len(sections), 3)
        self.assertEqual(sections[0].path, ("Top",))
        self.assertIn("### not heading", sections[0].body)
        self.assertEqual(sections[1].path, ("Top", "Child"))
        self.assertEqual(sections[2].path, ("Next",))

    def test_parser_outputs_deterministic_schema_with_manifest_reconciliation(self):
        first = parse_manifest_corpus(self.source, self.manifest, self.parsed, self.report)
        first_lines = self.parsed.read_text(encoding="utf-8")
        second = parse_manifest_corpus(self.source, self.manifest, self.parsed, self.report)
        second_lines = self.parsed.read_text(encoding="utf-8")
        self.assertEqual(first.pages_in, 4)
        self.assertEqual(first.skipped, [])
        self.assertEqual(first.documents_out, second.documents_out)
        self.assertEqual(first_lines, second_lines)
        documents = [json.loads(line) for line in first_lines.splitlines()]
        self.assertEqual(set(documents[0].keys()), {
            "id", "title", "section_path", "source_url", "version", "body", "has_code", "has_yaml"
        })
        self.assertTrue(any(doc["has_yaml"] for doc in documents))
        self.assertTrue(all(doc["version"] == "release-1.36" for doc in documents))
        self.assertTrue(all(doc["source_url"].startswith("https://github.com/kubernetes/website/blob/") for doc in documents))
        report = json.loads(self.report.read_text(encoding="utf-8"))
        self.assertEqual(report["pages_in"], 4)
        self.assertEqual(report["documents_out"], len(documents))
        self.assertEqual(len(report["hand_trace_candidates"]), 3)

    def test_manifest_drift_fails_closed(self):
        (self.source / "content/en/docs/tasks/run-application/run.md").write_text("# Changed\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Pinned source and manifest differ"):
            parse_manifest_corpus(self.source, self.manifest, self.parsed, self.report)


if __name__ == "__main__":
    unittest.main()
