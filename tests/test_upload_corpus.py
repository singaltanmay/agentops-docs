import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from ingestion.upload_corpus import verify_download


class CorpusDownloadTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        root = Path(self.temporary.name)
        self.download = root / "download"
        self.page = self.download / "content/en/docs/concepts/pods.md"
        self.page.parent.mkdir(parents=True)
        self.page.write_bytes(b"# Pods\n")
        self.manifest = root / "manifest.json"
        self.manifest.write_text(json.dumps({
            "commit": "a" * 40,
            "license": {"spdx_id": "CC-BY-4.0", "attribution": "The Kubernetes Authors"},
            "files": [{
                "path": "content/en/docs/concepts/pods.md", "bytes": 7,
                "sha256": hashlib.sha256(b"# Pods\n").hexdigest(),
            }],
        }), encoding="utf-8")
        self.blobs = [{
            "path": "content/en/docs/concepts/pods.md", "bytes": 7, "etag": '"version1"',
            "metadata": {
                "source_commit": "a" * 40, "license": "CC-BY-4.0",
                "attribution": "The Kubernetes Authors",
            },
        }]

    def test_exact_content_and_provenance_return_etag_guarded_receipt(self):
        result = verify_download(self.manifest, self.download, self.blobs)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["etag"], '"version1"')
        self.assertEqual(result[0]["sha256"], hashlib.sha256(b"# Pods\n").hexdigest())

    def test_equal_counts_with_wrong_paths_and_extra_downloads_fail(self):
        with self.assertRaisesRegex(ValueError, "Blob paths"):
            verify_download(self.manifest, self.download, [{**self.blobs[0], "path": "extra.md"}])
        (self.download / "extra.md").write_bytes(b"Extra")
        with self.assertRaisesRegex(ValueError, "Downloaded file paths"):
            verify_download(self.manifest, self.download, self.blobs)

    def test_same_size_corruption_bad_metadata_and_missing_etag_fail(self):
        self.page.write_bytes(b"# Bads\n")
        with self.assertRaisesRegex(ValueError, "content differs"):
            verify_download(self.manifest, self.download, self.blobs)
        self.page.write_bytes(b"# Pods\n")
        with self.assertRaisesRegex(ValueError, "provenance"):
            verify_download(
                self.manifest, self.download,
                [{**self.blobs[0], "metadata": {**self.blobs[0]["metadata"], "source_commit": "b" * 40}}],
            )
        with self.assertRaisesRegex(ValueError, "ETag"):
            verify_download(self.manifest, self.download, [{**self.blobs[0], "etag": ""}])


if __name__ == "__main__":
    unittest.main()
