import unittest

from ingestion.build_probe_v2 import build_probe_v2


def build_fixtures():
    categories = (
        ["factoid"] * 12
        + ["how_to"] * 8
        + ["config_yaml"] * 6
        + ["troubleshooting"] * 4
    )
    probe_v1 = [
        {
            "id": f"probe-{index:03d}",
            "category": category,
            "question": (
                "Repeated prerequisite question"
                if index in (27, 30)
                else f"Existing question {index}"
            ),
            "source_page": f"https://example.test/{index}",
            "expected_chunk_id": f"existing-{index}#c0000",
            "expected_parent_doc_id": f"existing-{index}",
            "expected_section_path": [],
        }
        for index, category in enumerate(categories, start=1)
    ]
    additions = []
    parsed_documents = []
    chunks = [
        {"chunk_id": f"existing-{index}#c0000"}
        for index in range(1, 31)
    ]
    for index, category in enumerate(categories, start=31):
        parent_id = f"added-section-{index}"
        origin = "issue_title" if index < 46 else "docs_derived"
        addition = {
            "id": f"probe-{index:03d}",
            "category": category,
            "question": f"Added question {index}",
            "parent_doc_id": parent_id,
            "source_origin": origin,
        }
        if origin == "issue_title":
            addition["source_issue_url"] = f"https://github.com/kubernetes/kubernetes/issues/{index}"
            addition["source_phrase"] = f"Source issue title {index}"
        additions.append(addition)
        parsed_documents.append(
            {
                "id": parent_id,
                "source_url": f"https://example.test/{index}",
                "section_path": [f"Section {index}"],
            }
        )
        chunks.append({"chunk_id": f"{parent_id}#c0000"})
    return probe_v1, additions, parsed_documents, chunks


class BuildProbeV2Tests(unittest.TestCase):
    def test_builds_60_rows_with_verified_targets_and_balanced_categories(self):
        inputs = build_fixtures()

        probes = build_probe_v2(*inputs)

        self.assertEqual(len(probes), 60)
        self.assertEqual(probes[26]["question"], "What prerequisites are listed for configuring access to multiple Kubernetes clusters?")
        self.assertEqual(probes[29]["question"], "What prerequisites are listed before creating an external load balancer?")
        self.assertEqual(probes[-1]["expected_chunk_id"], f"{probes[-1]['expected_parent_doc_id']}#c0000")

    def test_rejects_missing_chunk_targets(self):
        probe_v1, additions, parsed_documents, chunks = build_fixtures()
        chunks.pop()

        with self.assertRaisesRegex(ValueError, "missing chunk"):
            build_probe_v2(probe_v1, additions, parsed_documents, chunks)


if __name__ == "__main__":
    unittest.main()
