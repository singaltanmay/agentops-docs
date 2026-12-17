# Kubernetes corpus card

## Snapshot and scope

- Source: [kubernetes/website](https://github.com/kubernetes/website).
- Release branch: `release-1.36`.
- Pinned commit: `1de955ebabe7e17da1ebb4f582635491227f4157`.
- Prepared with agent assistance on 2026-12-09.
- Include only `*.md` beneath `content/en/docs/concepts/` and
  `content/en/docs/tasks/`, including section `_index.md` files.
- Exclude other languages, generated API reference pages, other documentation
  sections, and non-Markdown assets. The two scoped directories contain four
  excluded images (three PNGs and one SVG).
- This is raw Markdown, not a rendered website. Hugo shortcodes, includes,
  linked examples, and images are not expanded. Heading-aware ingestion is a
  later lesson.

| Measurement | Verified local result |
|---|---:|
| Markdown files | 396 |
| Concepts files | 176 |
| Tasks files | 220 |
| Files with code fences | 283 |
| Files with YAML fences | 158 |
| Total Markdown bytes | 3,867,084 |

These are files, not necessarily independently rendered article pages. The
lesson's approximate 1,000-page expectation was not used as a target.
An independent `git ls-tree` count confirmed all 396 scoped Markdown paths.

Fence counting recognizes backtick and tilde fences with up to three leading
spaces. YAML means an opening fence explicitly labelled `yaml` or `yml`
(case-insensitive); nested fence examples inside another fence do not count as
YAML blocks. Indented code and externally included YAML are not counted.

The tracked [manifest](corpus-manifest.json) records the source commit, license
hash, counts, and each file's source-relative path, byte length, SHA-256, and
fence flags. A repeat inventory produced the same manifest SHA-256:
`517f713da6a0b33abbb3674ab8060d5e649a8dbfd66056b217b8d4a01532a54b`.
The measured repeat inventory took 0.203 seconds locally; this is not a
download, upload, or indexing benchmark.

## License and attribution

Attribution: **The Kubernetes Authors**, source
[`kubernetes/website` at the pinned commit](https://github.com/kubernetes/website/tree/1de955ebabe7e17da1ebb4f582635491227f4157).
The snapshot's root [LICENSE](https://github.com/kubernetes/website/blob/1de955ebabe7e17da1ebb4f582635491227f4157/LICENSE)
was checked and identifies **Creative Commons Attribution 4.0 International
(CC BY 4.0)**, not CC BY-SA 4.0. See the
[license terms](https://creativecommons.org/licenses/by/4.0/).
Source Markdown is unmodified; only a subset is selected. Preserve source,
license, attribution, and any file-specific notices with downstream artifacts.

## Reproduce locally

Run from the project root. The upstream checkout is ignored by Git; do not
commit its source tree into this project.

For a **new checkout only**:

```bash
git clone --depth 1 --single-branch --branch release-1.36 \
  --filter=blob:none --sparse \
  https://github.com/kubernetes/website.git data/kubernetes-website
git -C data/kubernetes-website sparse-checkout set \
  content/en/docs/concepts content/en/docs/tasks
```

If the release branch has advanced, fetch the exact snapshot and select it in
that newly created upstream checkout. This moves only its local release branch,
not the project branch; do not run it over local upstream edits:

```bash
git -C data/kubernetes-website fetch --depth 1 origin \
  1de955ebabe7e17da1ebb4f582635491227f4157
git -C data/kubernetes-website switch -C release-1.36 \
  1de955ebabe7e17da1ebb4f582635491227f4157
```

Generate or verify the inventory:

```bash
.venv/bin/python -m ingestion.prepare_corpus \
  --branch release-1.36 \
  --commit 1de955ebabe7e17da1ebb4f582635491227f4157
sha256sum data/corpus-manifest.json
.venv/bin/python -m unittest discover -s tests -p test_prepare_corpus.py -v
```

The inventory rejects the wrong source repository, an incorrect commit, dirty
or missing source files, a changed license, and a mismatch between the pinned
Git tree and locally available Markdown paths. It makes no Azure calls.

## Day 8 parser output (assisted)

The heading-aware parser is implemented in
[parse_corpus.py](../ingestion/parse_corpus.py) with focused checks in
[test_parse_corpus.py](../tests/test_parse_corpus.py). It emits typed records
to [parsed.jsonl](parsed.jsonl) with this schema:

`id, title, section_path, source_url, version, body, has_code, has_yaml`

Current run over the pinned corpus:

- `pages_in`: 396 (matches manifest)
- `documents_out`: 3,682
- `skipped`: 0
- `empty_bodies`: 19

The run report is [parsed-report.json](parsed-report.json). Determinism check:
re-running the parser over unchanged input produced byte-identical JSONL output.
Independent reconciliation from raw Markdown headings (excluding in-fence lines)
also produced 3,682 sections, matching `wc -l data/parsed.jsonl`.

Three traceability smoke checks from parsed records to raw sources passed:

- `content/en/docs/concepts/_index.md#s0000`
- `content/en/docs/concepts/workloads/pods/pod-lifecycle.md#s0028`
- `content/en/docs/tasks/tools/install-kubectl-windows.md#s0009`

All three resolved their source page and `section_path` headings directly.
This keeps Week 3 citation debugging viable.

## Day 9 indexing + Day 10 recall comparison (assisted)

Config A (`heading_800`) indexing now completes end-to-end using
[index_config_a.py](../ingestion/index_config_a.py). The index uses a search-safe
`doc_key` (URL-safe base64 of `chunk_id`) as the Azure Search key field while
retaining original `chunk_id` for evaluation/debugging.

Live run report: [index-config-a-report.json](index-config-a-report.json)

- chunks in / uploaded / index count: `3771 / 3771 / 3771`
- embedding prompt tokens: `836157`
- embedding cost estimate: `USD 0.018395` (at documented assumption)
- duration: `6482.045` seconds

Probe scoring was run with
[score_recall.py](../ingestion/score_recall.py) using
[probe-v1.jsonl](../evals/probe-v1.jsonl).

- Combined summary:
  [recall-summary-all.json](../evals/recall-summary-all.json)
- Per-config summaries/details:
  - A (`heading_800`):
    [recall-summary-a.json](../evals/recall-summary-a.json),
    [recall-details-a.jsonl](../evals/recall-details-a.jsonl)
  - B (`heading_400`):
    [recall-summary-b.json](../evals/recall-summary-b.json),
    [recall-details-b.jsonl](../evals/recall-details-b.jsonl)
  - C (`fixed_1000_overlap_10pct`):
    [recall-summary-c.json](../evals/recall-summary-c.json),
    [recall-details-c.jsonl](../evals/recall-details-c.jsonl)
  - D (`fixed_500`):
    [recall-summary-d.json](../evals/recall-summary-d.json),
    [recall-details-d.jsonl](../evals/recall-details-d.jsonl)

Measured results over 30 probes:

| Config | Chunks | Recall@5 | Recall@10 |
|---|---:|---:|---:|
| A (`heading_800`) | 3771 | 0.8333 | 0.8667 |
| B (`heading_400`) | 4330 | 0.8333 | 0.8667 |
| C (`fixed_1000_overlap_10pct`) | 5746 | 0.8333 | 0.8667 |
| D (`fixed_500`) | 9066 | 0.8333 | 0.8667 |

Important execution constraint: Search Free quota could not hold multiple large
indexes simultaneously. Evaluation therefore reused a single index
(`agentops-day09-eval`) sequentially per config (index → score → replace).

## Day 11 integrated vectorization (assisted)

Search was upgraded to Basic and integrated vectorization was exercised with
managed identity on two scopes:

- subset run on 20 pages (`corpus-day11-subset`)
- full run on the 396-page pinned corpus (`corpus`)

Execution/reconciliation details are recorded in
[day11-integrated-vectorization-report.json](day11-integrated-vectorization-report.json).

Highlights:

- subset indexer status: success, 0 failed items, 0 warnings/errors
- full indexer main run status: success, 0 failed items, 0 warnings/errors
- subset reconciliation: integrated 201 vs parser 184 (delta +17)
- full reconciliation: integrated 3951 vs parser 3682 (delta +269)

## Day 13 embeddings A/B on winning chunk config (assisted)

Chunk config selected for this comparison: `heading_800` (3771 chunks).
Only the embedding model changed.

- Small baseline: [evals/recall-summary-a.json](../evals/recall-summary-a.json)
  and [data/index-config-a-report.json](index-config-a-report.json)
- Large run: [evals/day13-recall-summary-large.json](../evals/day13-recall-summary-large.json)
  and [data/index-config-a-large-report.json](index-config-a-large-report.json)
- Combined delta table:
  [evals/day13-embedding-ab.json](../evals/day13-embedding-ab.json)

Measured results (30 probes):

| Model | Dimensions | Recall@5 | Recall@10 | Prompt tokens | Estimated embed cost |
|---|---:|---:|---:|---:|---:|
| `text-embedding-3-small` | 1536 | 0.8333 | 0.8667 | 836,157 | USD 0.018395 |
| `text-embedding-3-large` | 3072 | 0.8333 | 0.8333 | 836,157 | USD 0.119570 |

Per-category deltas (large minus small):

- `config_yaml`: `0.0000` @5, `0.0000` @10
- `factoid`: `-0.0834` @5, `-0.0834` @10
- `how_to`: `+0.1250` @5, `+0.1250` @10
- `troubleshooting`: `0.0000` @5, `-0.2500` @10

Observed outcome: on this probe set, `3-large` increased embedding cost by ~6.5x
with no Recall@5 gain and lower Recall@10. Default remains
`text-embedding-3-small`.

## Days 14–16 retrieval experiment preparation (in progress)

The expanded 60-question set is in [probe-v2.jsonl](../evals/probe-v2.jsonl);
its 30 additions and provenance are in
[probe-v2-additions.jsonl](../evals/probe-v2-additions.jsonl). The build
validator checks every target against the selected `heading_800` chunks, checks
the required category mix, and records 15 additions phrased from closed,
labelled Kubernetes issue titles. Two duplicate generic prerequisite questions
in probe-v1 are clarified only in probe-v2; the historical probe-v1 file is
unchanged.

[compare_retrieval.py](../ingestion/compare_retrieval.py) compares vector-only,
BM25 keyword-only, and native hybrid (BM25 + vector fused by Azure AI Search's
RRF). Pass `--modes vector bm25 hybrid semantic` for the fourth mode; the
semantic query reranks the hybrid result set. It reports Recall@10 by category
and p50 query latency. The index definition includes a semantic configuration,
and [search.bicep](../infra/modules/search.bicep) selects the non-billable Free
ranker plan; Standard billing remains off.

[generate_answer_scorecard.py](../ingestion/generate_answer_scorecard.py)
prepares 30 stratified questions for two retrieval modes, generates up to 60
bounded answers, and writes a blinded scoring sheet separately from its mode
key. Neither cloud retrieval nor answer generation has been run yet.

### Upload and full read-back verification

The [upload script](../ingestion/upload_corpus.py) is specific to the approved
existing subscription, account, and container. Run only after approving its
storage and operation charges:

```bash
.venv/bin/python -m ingestion.upload_corpus
```

It revalidates the source inventory, active subscription, private container,
and empty baseline. It uploads only Markdown in the two scopes, using Entra
login, block blobs, no overwrites, transport MD5 validation, and source/license
metadata. It downloads all Markdown into a temporary directory, compares exact
path sets, sizes, and SHA-256 values, and checks that Blob ETags/metadata did not
change during verification. The temporary download is cleaned up automatically.

The persistent `data/corpus-blob-receipt.json` starts in `uploading` status,
then records the uploaded inventory before download verification, and becomes
`verified` only after all checks pass. Errors exit nonzero without automatic
cleanup. The script refuses an existing receipt or nonempty container; it is
an initial-load command, not a resumption, reindexing, or destructive sync tool.
Inspect partial receipts and the live inventory before any manual recovery.
Do not delete the receipt just to force a rerun.

Focused checks:

```bash
.venv/bin/python -m unittest discover -s tests -p '*corpus*.py' -v
```

## Cloud checkpoint: assisted, verified 2026-12-09

Target: the existing private `corpus` container in `stn6427cwl3zfzo`.
Blob names preserve each manifest file's source-relative path. Only the 396
scoped Markdown files were uploaded, not the checkout's `.git`, images, or
this local corpus card.

On 2026-12-09, after explicit approval:

- The authenticated live API smoke passed: both completions and exact health
  returned 200; missing/malformed caller tokens returned 401.
- Storage Blob Data Contributor was granted to the signed-in CLI identity,
  scoped only to this existing container. Keyless read-back succeeded and
  confirmed an empty private container before the upload.
- No account keys, new resources, tier upgrades, or app permission changes
  were used.
- Separately approved upload and full read-back verification passed.
  The [receipt](corpus-blob-receipt.json) records `status: verified`, 396 files,
  3,867,084 bytes, each blob's ETag and verified SHA-256, the manifest hash,
  and start/completion timestamps. Final remote inventory was unchanged.
- Verification completed at `2026-12-09T19:59:57.663754+00:00`. Total script
  wall time was 198.567 seconds, including preflight, upload, complete
  download, hash checks, and final inventory read-back.
- Keep this pinned corpus as the ingestion baseline: exact Git scope,
  local manifest, and downloaded Blob content agree. No fallback was needed.
  Search ingestion, embeddings, retrieval, and RAG remain unimplemented.

The exact new role assignment is:

```text
/subscriptions/8b2c2a42-74c5-4f5d-a76d-d8043bff2532/resourceGroups/rg-agentops-dev/providers/Microsoft.Storage/storageAccounts/stn6427cwl3zfzo/blobServices/default/containers/corpus/providers/Microsoft.Authorization/roleAssignments/d88846e0-6dc3-42d5-be95-9143d03c81ea
```

Revoke only when explicitly retiring this CLI data access; later ingestion
or corpus maintenance may still need it:

```bash
az role assignment delete --ids \
  /subscriptions/8b2c2a42-74c5-4f5d-a76d-d8043bff2532/resourceGroups/rg-agentops-dev/providers/Microsoft.Storage/storageAccounts/stn6427cwl3zfzo/blobServices/default/containers/corpus/providers/Microsoft.Authorization/roleAssignments/d88846e0-6dc3-42d5-be95-9143d03c81ea
```

### Approved upload estimate, not a reconciled invoice

Central India public retail prices queried on 2026-12-09 from the
[Azure Retail Prices API](https://prices.azure.com/api/retail/prices),
`General Block Blob v2`, `Hot LRS`, INR:

| Meter | Public retail rate |
|---|---:|
| Data stored, first tier | INR 1.8582 / GB-month |
| Write operations | INR 5.11 / 10,000 |
| Read operations | INR 0.4088 / 10,000 |
| List operations | INR 5.11 / 10,000 |

For 396 small files, one write and one read each are approximately INR 0.219
combined; 3,867,084 bytes stored for a month are less than INR 0.01 at this
rate. Allow under INR 1 for the planned single upload, full verification
download, and a few listings before taxes and any transfer charges; this is
an estimate, not a financial cap or a subscription-specific quote. Retries,
extra transactions, egress, and account-wide usage can change the total.
No Search indexing or embedding calls were made for this upload.

The subscription and empty-container baseline were reverified before upload.
All manifest Markdown paths were uploaded without overwrites, with
source/license metadata. The complete Blob path set, count, sizes, and downloaded
SHA-256 values matched the manifest; ETags are retained in the receipt.
This checkpoint is technically complete with agent assistance. Unaided mastery
was not assessed. No commit, push, resource teardown, or cleanup was performed.

Cleanup, only if explicitly requested: for each newly created path in that
receipt, use the following exact account/container operation, replacing the
name and ETag with that receipt entry. `--if-match` prevents deleting content
changed after verification. Stop on any mismatch; never use container deletion
or an unrestricted batch-delete pattern.

```bash
az storage blob delete \
  --subscription 8b2c2a42-74c5-4f5d-a76d-d8043bff2532 \
  --account-name stn6427cwl3zfzo --container-name corpus --auth-mode login \
  --name '<exact newly created manifest path from receipt>' \
  --if-match '<recorded ETag for that path>'
```

## Contamination and fallback

Kubernetes documentation may already be represented in model training data.
A plausible answer is not proof of successful retrieval: future evaluation
must check citations against real retrieved chunk IDs and include
release-specific questions.

If vector-only baselines score suspiciously high on answer correctness while
citation accuracy is poor, evaluate the documented SEC EDGAR fallback before
changing the corpus. No fallback has been selected.
