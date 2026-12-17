# Decision 001 — Chunking and embedding defaults

Date: 2026-12-11

Status: accepted

## Context

Week 2 required a stable retrieval default from measured probe-v1 recall, not
from assumptions. We first compared four chunking configurations with
`text-embedding-3-small`, then ran Day 13 embedding A/B (`3-small` vs `3-large`)
on the winning chunk config with all other variables frozen.

## Options considered

### Chunking

- A: `heading_800` (3771 chunks)
- B: `heading_400` (4330 chunks)
- C: `fixed_1000_overlap_10pct` (5746 chunks)
- D: `fixed_500` (9066 chunks)

All four produced identical probe-v1 recall:
- Recall@5 = 0.8333
- Recall@10 = 0.8667

### Embeddings on winning chunk config (`heading_800`)

- `text-embedding-3-small` (1536-dim)
- `text-embedding-3-large` (3072-dim)

Measured results (30 probes):

| Model | Recall@5 | Recall@10 | Prompt tokens | Estimated embedding cost |
|---|---:|---:|---:|---:|
| `text-embedding-3-small` | 0.8333 | 0.8667 | 836,157 | USD 0.018395 |
| `text-embedding-3-large` | 0.8333 | 0.8333 | 836,157 | USD 0.119570 |

Per-category changes for large minus small are recorded in
[evals/day13-embedding-ab.json](../../evals/day13-embedding-ab.json).

## Decision

Ship these defaults:

1. Chunking: `heading_800`
2. Embedding model: `text-embedding-3-small`
3. Vector dimensions: 1536

Reason:
- Chunking configs are tied on measured recall, so we keep the lowest-chunk
  tied option for simpler/faster indexing footprint.
- `3-large` does not improve Recall@5 and is worse on Recall@10 on probe-v1
  while costing ~6.5x more per embedding token.

## Consequences

- Keep `3-large` deployed only for future experiments; it is not the default.
- Day 11 integrated vectorization and custom ingestion should both continue to
  use the small embedding default unless this decision flips.

## Flip condition

Revisit this decision if any of the following occurs:

1. Probe set expands/relabels enough to change ranking stability, or
2. Week 4 golden/eval evidence shows sustained retrieval regression under
   this default, or
3. Price/perf characteristics of available embedding models materially change.
