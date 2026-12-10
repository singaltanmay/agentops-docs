import hashlib
import subprocess
import tempfile
import unittest
from pathlib import Path

from ingestion.prepare_corpus import REPOSITORY, SCOPES, build_manifest, fence_features


class PrepareCorpusTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.source = Path(self.temporary.name)
        self.git("init", "--quiet")
        self.git("checkout", "--quiet", "-b", "release-1.36")
        self.git("remote", "add", "origin", REPOSITORY)
        for scope in SCOPES:
            (self.source / scope).mkdir(parents=True)
        self.page = self.source / SCOPES[0] / "pods.md"
        self.page.write_text("# Pods\n```yaml\nkind: Pod\n```\n", encoding="utf-8")
        (self.source / SCOPES[1] / "_index.md").write_text("# Tasks\n", encoding="utf-8")
        (self.source / "LICENSE").write_text("Attribution 4.0 International\n", encoding="utf-8")
        (self.source / "excluded.md").write_text("Outside scope\n", encoding="utf-8")
        self.commit = self.save()

    def git(self, *args):
        return subprocess.check_output(
            ["git", "-C", str(self.source), *args], text=True
        ).strip()

    def save(self):
        self.git("add", ".")
        self.git(
            "-c", "user.name=Corpus Test", "-c", "user.email=corpus@example.invalid",
            "-c", "commit.gpgsign=false", "commit", "--quiet", "-m", "Fixture",
            "-m", "Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>",
        )
        return self.git("rev-parse", "HEAD")

    def test_inventory_is_scoped_deterministic_and_matches_source_bytes(self):
        manifest = build_manifest(self.source, "release-1.36", self.commit)
        self.assertEqual(manifest, build_manifest(self.source, "release-1.36", self.commit))
        self.assertEqual(manifest["counts"], {
            "markdown_files": 2,
            "files_with_code_fences": 1,
            "files_with_yaml_fences": 1,
            "bytes": len(self.page.read_bytes()) + len(b"# Tasks\n"),
            "by_scope": {scope: 1 for scope in SCOPES},
        })
        self.assertEqual(manifest["files"][0]["sha256"], hashlib.sha256(self.page.read_bytes()).hexdigest())
        self.assertEqual(manifest["files"][1]["path"], SCOPES[1] + "/_index.md")

    def test_wrong_pin_dirty_and_missing_pages_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "pinned commit"):
            build_manifest(self.source, "release-1.36", "0" * 40)
        self.page.write_text("Changed\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "clean"):
            build_manifest(self.source, "release-1.36", self.commit)
        self.page.unlink()
        with self.assertRaisesRegex(ValueError, "clean"):
            build_manifest(self.source, "release-1.36", self.commit)

    def test_untracked_pages_and_changed_license_are_rejected(self):
        (self.source / SCOPES[0] / "extra.md").write_text("Extra\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "clean"):
            build_manifest(self.source, "release-1.36", self.commit)
        (self.source / "LICENSE").write_text("Different license\n", encoding="utf-8")
        commit = self.save()
        with self.assertRaisesRegex(ValueError, "license changed"):
            build_manifest(self.source, "release-1.36", commit)

    def test_fence_counts_distinguish_yaml_from_nested_examples_and_prose(self):
        for text, expected in [
            ("yaml in prose\n    ```yaml\n", (False, False)),
            ("```python\nprint('yaml')\n```\n", (True, False)),
            ("~~~yml\nkind: Pod\n~~~\n", (True, True)),
            ("````markdown\n```yaml\nkind: Pod\n```\n````\n", (True, False)),
            ("```sh\n~~~yaml\n```\n```yaml\nkind: Pod\n```\n", (True, True)),
        ]:
            with self.subTest(text=text):
                self.assertEqual(fence_features(text), expected)


if __name__ == "__main__":
    unittest.main()
