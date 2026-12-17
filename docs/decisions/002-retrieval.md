# Decision 002 — Retrieval configuration (provisional)

Date: 2026-12-17
Status: **provisional; human answer-quality review and top-k selection pending**

## Context

The fresh 3,771-chunk index uses the
[selected chunking and embedding defaults](001-chunking-and-embeddings.md).
The 60-row probe-v2 comparison was repeated independently without changing inputs.
Overall and per-category scores reproduced exactly; latency did not, and is not
expected to be numerically identical.

## Measured retrieval results

| Mode | Recall@10 | YAML/config | Factoid | How-to | Troubleshooting | First-run p50 Search ms |
|---|---:|---:|---:|---:|---:|---:|
| Vector | 0.8833 | 0.9167 | 0.9167 | 0.8750 | 0.7500 | 1177.32 |
| BM25 | 0.7000 | 0.5000 | 0.7917 | 0.6875 | 0.7500 | 975.84 |
| Hybrid | 0.8833 | 0.9167 | 0.9167 | 0.8750 | 0.7500 | 1309.31 |
| Hybrid + semantic | 0.8833 | 0.9167 | 0.9583 | 0.8750 | 0.6250 | 1364.37 |

Sources: [first run](../../evals/day15-retrieval-comparison.json),
[independent repeat](../../evals/day15-retrieval-repeat.json),
[per-question results](../../evals/day15-retrieval-details.jsonl).
Here the scorer reports the fraction of questions with at least one acceptable
target chunk/section in the top ten, rather than exhaustive recall over every
potentially relevant document. Latency is client-observed Search-call time only,
not query embedding, generation, or an end-to-end service guarantee.

### Interim read

Vector and hybrid tied overall and in every category, so this experiment does not
establish a quality benefit from adding BM25 to vector retrieval.
Contrary to the corpus hypothesis, BM25 retrieved an acceptable target on only
6/12 YAML/config questions, versus 11/12 for vector and hybrid.
Semantic reranking gained one factoid hit but lost one troubleshooting hit, while
its two how-to changes cancelled each other.
It did not improve overall Recall@10 and had the highest measured median Search
latency in both runs.
It therefore still needs answer-correctness evidence to justify adoption; retrieval
presence alone is insufficient to select the product configuration.

## Integration baseline, not a final winner

The API preview explicitly uses `hybrid`, top-k **5**, without semantic reranking.
This keeps the retrieve/generate/validate/UI path testable while human review is
pending; it is not a claim that hybrid beats vector or that top-k 5 is optimal.
The deployment and UI are labelled experimental. No automated fallback changes
the selected mode if a service fails.

Semantic ranking remains on its **Free** service plan. No Standard billing,
agentic query fan-out, or implicit billable upgrade is enabled. Semantic experiments
use at least 50 vector candidates for reranking, while returning the same top ten
for evaluation.

## Limitations and completion conditions

The [blinded scorecard](../../evals/day16-answer-scorecard.json) contains 60 answers
for 30 questions under hybrid and semantic retrieval, all with `score: null`.
Generation used 103,787 input and 10,007 output tokens, estimated **USD 0.057526**.
The [separate key/report](../../evals/day16-answer-key.json) maps modes; reviewers
should not open it before labelling. These answers use a shared, bounded 180-token
plain-text generation setup, not the product's 700-token structured-output contract;
the product has its own citation/refusal checkpoint.

### Human scoring rubric (write labels before unblinding)

- **Correct:** answers the requested question, all material claims are supported by
  the pinned documentation, and no essential qualification or step is missing.
- **Partial:** contains supported, useful information but omits a requested detail or
  important qualification without making a materially contradictory claim.
- **Wrong:** contradicts the documentation, invents a material fact, fails the core
  request, or refuses despite sufficient supporting evidence.

Record a short evidence-based reason for each score. Visible truncation is part of
the evaluated output, not something to silently repair. Re-score five answers blind
under the same rubric and report agreement; agent-produced labels cannot be called
human judgements.

### Remaining limitations and completion conditions

- Some original probes ask generic section-summary questions, and probe-029 includes
  a Hugo heading shortcode. Preserve this frozen evidence; improve the next
  evaluation version rather than relabelling results to favour a mode.
- Category sizes are small, particularly eight troubleshooting questions. Do not
  generalize the observed differences to all Kubernetes workloads.
- Complete the 30-question/two-mode blinded answer scorecard using an explicit
  correctness rubric, retaining refusals and truncated/unsupported answers.
- Re-score five human-labelled answers for consistency; do not substitute agent
  labels or mocked results for human evidence.
- Evaluate final context top-k alongside correctness, latency and token cost.
  Freeze the decision and probe/table revision only after these gates pass.
