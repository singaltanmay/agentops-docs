# Progress — Tracker + Evidence Log

One row per lesson. **Status values:** `not started` · `in progress` · `assisted` · `mastered`.

- `assisted` = completed, but at least one step was demonstrated for you (hint-ladder bottom-out). Carries a **repair probe within 48 h**; the status only becomes `mastered` when that probe passes unaided.
- `mastered` = independent verification passed **and** the unaided probe passed, on evidence — never on self-report (see [HOW-WE-LEARN.md](HOW-WE-LEARN.md)).
- A status change without an evidence-log entry (below) does not count.

## Month 1 — Production RAG (Days 1–31)

| ✓ | Day | Lesson | Status |
|---|---|---|---|
| ☑ | 1 | Toolchain, repo, and the budget | assisted |
| ☑ | 2 | Bicep core I — storage, secrets, monitoring with caps | assisted |
| ☑ | 3 | Bicep core II — Azure OpenAI + AI Search Free | assisted |
| ☑ | 4 | Keyless access — managed identity + RBAC | assisted |
| ☑ | 5 | Walking skeleton — live completion from a container | assisted |
| ☑ | 6 | The corpus — Kubernetes docs, pinned and counted | assisted |
| ☑ | 7 | Week 1 gate — teardown and clean redeploy | assisted |
| ☑ | 8 | Ingestion I — your own heading-aware parser | assisted |
| ☑ | 9 | Chunking — four configurations, one index design | assisted |
| ☑ | 10 | The probe set — 30 questions with known answers | assisted |
| ☑ | 11 | Ingestion II — integrated vectorization, head-to-head | assisted |
| ☑ | 12 | Rest / review — Week 2 mixed check so far | assisted |
| ☑ | 13 | Embeddings A/B + the chunking decision | assisted |
| ◐ | 14 | Week 2 gate — one-command reindex, reconciled | in progress |
| ☑ | 15 | Retrieval I — vector vs BM25 vs hybrid, honestly compared | assisted |
| ◐ | 16 | Retrieval II — semantic ranker + the winner ships | in progress |
| ☑ | 17 | Cited-answer API — structured outputs + refusals | assisted |
| ◐ | 18 | Minimal UI + per-stage tracing | in progress |
| ◐ | 19 | Rest / review — retrieval consolidation | in progress |
| ◐ | 20 | CI/CD — deploy on merge, from GitHub Actions | in progress |
| ☐ | 21 | Week 3 gate — the product, audited | not started |
| ☐ | 22 | Golden set I — design + first docs-derived batch | not started |
| ☐ | 23 | Golden set II — docs batch 2 + multi-hop | not started |
| ☐ | 24 | Golden set III — issue-derived troubleshooting rows | not started |
| ☐ | 25 | Golden set IV — adversarial rows + freeze golden-v1.0 | not started |
| ☐ | 26 | Rest / review — evals readiness check | not started |
| ☐ | 27 | Ragas wiring — 20 rows before 160 | not started |
| ☐ | 28 | The first Ragas report — winner vs ablation | not started |
| ☐ | 29 | Failure analysis — the taxonomy is the deliverable | not started |
| ☐ | 30 | Month 1 retrospective — spend, surprises, Month 2 backlog | not started |
| ☐ | 31 | Buffer / polish — close the month clean | not started |

## Month 2 — RAG Hardening + Agents

| Lesson | Title | Status |
|---|---|---|
| W1·L1 | Ablation harness — freeze the experiment protocol | not started |
| W1·L2 | Query rewriting — multi-query and decomposition, measured | not started |
| W1·L3 | HyDE-style hypothetical-document retrieval, measured | not started |
| W1·L4 | Contextual retrieval — chunk context prefixes, measured | not started |
| W1·L5 | Consolidation — ablation table v1 and the Week 1 mixed gate | not started |
| W1·L6 | Deep build — reranker depth and top-k sweep; ablation report draft | not started |
| W2·L1 | Postgres joins — provision B1ms in IaC with stop/start discipline | not started |
| W2·L2 | App-state schema — users, conversations, feedback labels | not started |
| W2·L3 | Eval results move to Postgres | not started |
| W2·L4 | pgvector on the same instance — corpus copy indexed | not started |
| W2·L5 | Consolidation — state-layer mixed gate + LangGraph state design prep | not started |
| W2·L6 | Deep build — pgvector vs AI Search head-to-head + verdict | not started |
| W3·L1 | The raw agent loop — ReAct without a framework | not started |
| W3·L2 | Tool design — schemas, error returns, and least privilege | not started |
| W3·L3 | Stopping, budgets, and loop safety | not started |
| W3·L4 | More tools — calculator/code sandbox and issue lookup, scoped | not started |
| W3·L5 | Consolidation — agent failure taxonomy v1 + mixed gate | not started |
| W3·L6 | Deep build — the 50-task multi-step benchmark: agent vs RAG baseline | not started |
| W4·L1 | Routing — classify first, then commit to a path | not started |
| W4·L2 | Evaluator-optimizer — generate, judge, revise, measured | not started |
| W4·L3 | Parallelization — fan out independent sub-questions (read-only) | not started |
| W4·L4 | Agent eval wiring — success, cost, and failure, per run | not started |
| W4·L5 | Consolidation — Month 2 mixed gate | not started |
| W4·L6 | Deep build — Month 2 gate: ablation report published + agent v1 review | not started |

## Month 3 — Agentic Systems + MCP

| Lesson | Title | Status |
|---|---|---|
| W1·L1 | LangGraph rebuild I — the raw loop as a state graph | not started |
| W1·L2 | LangGraph rebuild II — workflow patterns as subgraphs | not started |
| W1·L3 | Durable state — Postgres checkpointer and resume | not started |
| W1·L4 | The human-approval gate — a write tool, paused for a human | not started |
| W1·L5 | Consolidation — migration mixed gate + durability drills | not started |
| W1·L6 | Deep build — migration review: graph agent on the full benchmark | not started |
| W2·L1 | MCP fundamentals — your tools as a protocol server (local) | not started |
| W2·L2 | The full tool surface over MCP — golden-set and eval tools | not started |
| W2·L3 | Host the MCP server — Streamable HTTP on Container Apps | not started |
| W2·L4 | Two clients, one server — the agent and an external client | not started |
| W2·L5 | Consolidation — MCP mixed gate + threat-model draft | not started |
| W2·L6 | Deep build — MCP server hardening pass + contract freeze | not started |
| W3·L1 | Context budgets — what the model sees, metered | not started |
| W3·L2 | Compaction + structured note-taking | not started |
| W3·L3 | Model routing — cost/latency tiers inside the agent | not started |
| W3·L4 | The agent UI — streaming traces and approval gates in TypeScript | not started |
| W3·L5 | Consolidation — context-engineering mixed gate | not started |
| W3·L6 | Deep build — long-task endurance run + context report | not started |
| W4·L1 | Online traces — per-step tracing with cost per outcome | not started |
| W4·L2 | Cost/latency routing across the whole system + SLOs | not started |
| W4·L3 | Failure analysis II — agent traces at volume | not started |
| W4·L4 | Month 3 integration — the ambient pattern: event-driven trigger | not started |
| W4·L5 | Consolidation — Month 3 mixed gate | not started |
| W4·L6 | Deep build — Month 3 gate: full-system review + Month 4 readiness | not started |

## Month 4 — Evals, Observability & Security

| Lesson | Title | Status |
|---|---|---|
| W1·L1 | One eval runner — RAG and agent suites behind a single harness | not started |
| W1·L2 | Deterministic checks first — the scorer layer that isn't a judge | not started |
| W1·L3 | Failure-analysis sprint — 100 traces, read by you | not started |
| W1·L4 | Eval design from the taxonomy — per-category eval specs | not started |
| W1·L5 | Consolidation — evals mixed gate + labelling prep | not started |
| W1·L6 | Deep build — the eval platform v1 freeze | not started |
| W2·L1 | Human labelling sprint — 120 outputs, your labels | not started |
| W2·L2 | Binary judges per category — build and first light | not started |
| W2·L3 | Calibration I — fix the judge from its disagreements | not started |
| W2·L4 | Calibration II — judge bias checks (position, verbosity, self-preference) | not started |
| W2·L5 | Consolidation — calibration mixed gate | not started |
| W2·L6 | Deep build — online eval wiring: sampled production scoring | not started |
| W3·L1 | promptfoo as the CI harness — eval suites in CI shape | not started |
| W3·L2 | The regression gate — thresholds, baselines, and the red-run drill | not started |
| W3·L3 | Nightly deep eval + drift watch | not started |
| W3·L4 | Observability deepening — dashboards from the span schema | not started |
| W3·L5 | Consolidation — gates mixed gate + red-team prep | not started |
| W3·L6 | Deep build — gate hardening rehearsal: break it, fix it, prove it | not started |
| W4·L1 | Red team I — promptfoo redteam suite against your own system | not started |
| W4·L2 | Red team II — fixed sets: injections corpus + AgentDojo | not started |
| W4·L3 | The lethal-trifecta audit — tool combinations, not tools | not started |
| W4·L4 | Hardening + Prompt Shields — defence in depth, measured | not started |
| W4·L5 | Consolidation — security mixed gate + Month 4 evidence review | not started |
| W4·L6 | Deep build — Month 4 gate: full platform regression + security re-test | not started |

## Month 5 — FDE Capstone

| Lesson | Title | Status |
|---|---|---|
| W1·L1 | The customer brief — scope, constraints, success criteria | not started |
| W1·L2 | Messy data onboarding — the customer's corpus, honestly | not started |
| W1·L3 | Permissions become real — document-level access control | not started |
| W1·L4 | The customer golden set — evals in the customer's domain | not started |
| W1·L5 | Consolidation — deployment-readiness gate | not started |
| W1·L6 | Deep build — deployment v1: the customer environment | not started |
| W2·L1 | Field findings loop I — first usage, first fixes | not started |
| W2·L2 | The requirement change — absorb it like an FDE | not started |
| W2·L3 | Customer-domain tuning — close the measured gaps | not started |
| W2·L4 | Adoption + outcome measurement — did it work for the customer? | not started |
| W2·L5 | Consolidation — capstone mixed gate (deployment half) | not started |
| W2·L6 | Deep build — deployment report v1 + stakeholder review | not started |
| W3·L1 | Read-only multi-agent design — orchestrator-workers, scoped hard | not started |
| W3·L2 | Build the orchestrator-workers extension | not started |
| W3·L3 | The head-to-head — multi-agent vs single-agent control | not started |
| W3·L4 | LoRA experiment I — dataset from failure data + the envelope | not started |
| W3·L5 | LoRA experiment II — run it, eval it, verdict it | not started |
| W3·L6 | Deep build — extensions integrated: multi mode + LoRA verdict into the deployment | not started |
| W4·L1 | Hardening I — load, caching, and cost optimisation | not started |
| W4·L2 | Hardening II — failure drills: kill things on purpose | not started |
| W4·L3 | The runbook — operate the Workbench without you | not started |
| W4·L4 | Platform packaging — MCP plug-in docs + onboarding another tool | not started |
| W4·L5 | Consolidation — capstone mixed gate (extensions + ops) | not started |
| W4·L6 | Deep build — Month 5 gate: the whole system, reviewed as a product | not started |

## Month 6 — Interview Phase

| Lesson | Title | Status |
|---|---|---|
| W1·L1 | The system-design frame — quality / latency / cost / evals / security, every time | not started |
| W1·L2 | Write-up 1 — the RAG ablation story, published | not started |
| W1·L3 | Timed design #2 — the research agent (multi-source, citations, cost honesty) | not started |
| W1·L4 | Write-up 2 — the evals + judge-calibration story, published | not started |
| W1·L5 | Consolidation — design-drill mixed gate + frame card freeze | not started |
| W1·L6 | Deep build — two full designs back-to-back (eval platform + doc-QA at scale) | not started |
| W2·L1 | Write-up 3 — the red-team story, published + portfolio index | not started |
| W2·L2 | Coding reps I — production Python under interview conditions | not started |
| W2·L3 | Live trace-debugging drill — diagnose an agent from its trace | not started |
| W2·L4 | Coding reps II — DSA refresh at senior-SWE level | not started |
| W2·L5 | Consolidation — coding mixed gate | not started |
| W2·L6 | Deep build — the full timed coding set + demo environment check | not started |
| W3·L1 | The story bank — P1–P4 as STAR stories with numbers | not started |
| W3·L2 | FDE drill I — customer discovery role-play | not started |
| W3·L3 | FDE drill II — ambiguous brief → shipped plan in 90 minutes | not started |
| W3·L4 | Behavioural reps — the hard questions, answered from the bank | not started |
| W3·L5 | Consolidation — narrative mixed gate + applications audit | not started |
| W3·L6 | Deep build — the full FDE exercise: discovery → plan → pitch, end to end | not started |
| W4·L1 | Mock loop I — system design + project deep-dive | not started |
| W4·L2 | Mock loop II — coding screen + behavioural, back-to-back | not started |
| W4·L3 | The repair sprint — close the final gap set | not started |
| W4·L4 | Targeted application wave — fit-first, evidence-attached | not started |
| W4·L5 | Consolidation — final readiness gate | not started |
| W4·L6 | Deep build — negotiation prep + the course retrospective | not started |

## Evidence log

One entry per status change. Format:

```
### <Month/Day or Lesson ID> — <new status> — <date>
- Checkpoint: <what was run> → <observed result vs expected>
- Probe: <type: generative/prediction/transfer/planted-bug/teach-back> → <result>
- Confidence calibration: <stated % vs outcome, where notable>
- Notes: <error class of any failure; repair-probe due date if assisted>
```

### Month 1 / Days 14–20 — implementation and live verification in progress — 2026-12-17

- Agent-written factual summary: implementation is agent-assisted. Unaided mastery
  was not assessed. The learner approved a US$1 model-experiment envelope and
  separately approved bounded UI hosting, identity setup, and a scoped commit/PR
  with **no merge**. These approvals are not hard spending caps.
- Day 14: a fresh index `agentops-day14-small-20261217` on the existing Search
  Basic service reconciled **3,771 / 3,771 / 3,771** input/uploaded/indexed chunks.
  Model: `text-embedding-3-small`, 1,536 dimensions, 836,157 input tokens,
  estimated embedding cost **USD 0.018395**, wall time **6,532.663 seconds
  (108.88 minutes)**. See [reindex report](../data/day14-reindex-report.json).
  Existing indexes were preserved. The original **under-30-minute gate failed**
  at the unchanged 10k-TPM deployment quota; it is not marked complete.
- The rebuilt index reproduced probe-v1 Recall@5 **0.8333**, Recall@10 **0.8667**:
  [summary](../evals/day14-recall-summary.json),
  [details](../evals/day14-recall-details.jsonl). Independent live Search retrieval
  also returned a result.
- Day 15: the 60-question, four-mode experiment ran twice. Overall and per-category
  hit/recall scores reproduced exactly; measured latency varied as expected.
  Vector/hybrid/semantic each scored **0.8833** overall, BM25 **0.7000**.
  First-run median Search-call latencies were **1,177 / 976 / 1,309 / 1,364 ms**
  for vector/BM25/hybrid/semantic respectively. These exclude query embedding and
  generation and are not an end-to-end production SLO. Evidence:
  [first table](../evals/day15-retrieval-comparison.json),
  [repeat table](../evals/day15-retrieval-repeat.json),
  [raw first results](../evals/day15-retrieval-details.jsonl),
  [raw repeat results](../evals/day15-retrieval-repeat-details.jsonl).
- Day 16: semantic ranking was explicitly enabled on the **Free** plan only.
  Semantic queries feed at least 50 vector candidates to the reranker and fail
  rather than silently accepting a partial semantic result. Human correctness
  scoring and the final retrieval/top-k decision are still pending. Some probe-v2
  questions are ambiguous generic heading summaries; one contains an unexpanded
  Hugo heading shortcode. Those limitations are retained as findings, not silently
  rewritten after seeing results.
- Generated **60 blinded answers** for 30 questions under hybrid and semantic
  retrieval: 103,787 input / 10,007 output tokens, estimated **USD 0.057526**.
  The [scorecard](../evals/day16-answer-scorecard.json) remains entirely unscored;
  [Decision 002](decisions/002-retrieval.md) now defines correct/partial/wrong and
  blind re-scoring. This is not human answer-quality evidence.
- Day 17 implementation: strict `/ask` schema, bounded query embedding/context/
  generation, citation-membership validation and canonical section-path lookup, explicit errors,
  no-results refusal, and authenticated citation lookup. `hybrid`, top-k 5 is
  explicitly a **provisional integration baseline**, not a measured final winner.
- Day 18 implementation: Next.js 16.5.3 / React 19.3.1 / TypeScript UI with MSAL
  authorization-code/PKCE login, same-origin API proxy, citation expansion and
  durable feedback. A real local browser interaction asked, expanded and labelled
  an answer; its feedback ID independently resolved to a JSONL record. Azure
  services were mocked for that fixture, so this is not live answer-quality evidence.
  Per-stage trace tests verify request/embedding/retrieval/generation/validation
  correlation and exclude prompt, answer, credential and malformed-output contents.
  Reranking remains inside measured Search latency; no artificial rerank span.
- Azure preview deployment `day20-preview` succeeded. Both HTTPS apps responded;
  UI auth configuration and exact API health passed, and unauthenticated `/ask`
  returned **401**. UI: <https://ca-agentops-ui-dev-n6427cwl3zfzo.kindsand-4af2cd79.centralindia.azurecontainerapps.io>.
  Min/max replicas remain **0/1**. Initial UI image build failed because CLI selected
  the root Python Dockerfile; the corrected explicit UI Dockerfile path built
  successfully. Existing caller authentication was preserved, not replaced with
  the older lesson's anonymous-ingress instruction.
- The initial live checkpoint passed six answers, then correctly rejected answer
  seven with **502**: the model omitted a breadcrumb ancestor for a
  PersistentVolumeClaim citation (trace `ca93457b537f65697c743423a938d5c6`).
  A stronger copying prompt still failed. The structural fix constrains generated
  citation IDs to the retrieved set and attaches complete source metadata on the
  server; the same live question then passed unchanged membership checks.
  Unknown/duplicate references and malformed outputs still fail explicitly.
- Final live checkpoint **passed** against API revision `--0000003`: **15/15**
  schema-valid responses, **10/10** supported answers, **32/32** claimed citations
  independently resolved with matching complete section paths, and **5/5** correct
  refusals. Nonzero trace and request IDs were required on every response.
  [Machine-readable report](../evals/day17-live-smoke.json).
  This verifies the API contract, citation resolution and sampled refusal behavior,
  **not** answer faithfulness or factual correctness. Day 17 is assisted on the
  explicitly provisional hybrid/top-k-5 baseline; Day 16's final selection remains open.
- Live telemetry reached App Insights: 16 correlated stage rows spanning
  `rag.embed`, `rag.retrieve`, `rag.generate`, and `rag.validate`
  ([content-free query result](../evals/day18-live-telemetry.json)).
  Live logs also exposed an exporter using the global proxy tracer provider;
  passing the application's actual provider explicitly fixes that configuration.
  The saved query result now joins the first four request IDs from the final
  checkpoint to all four stages each. Final-revision sampled logs showed no
  recurrence of the exporter or citation-validation failures.
- The deployed UI proxy rejected anonymous feedback (**401**), accepted an
  authenticated synthetic record (**201**), and an independent Blob GET matched
  every persisted field ([receipt](../evals/day18-live-feedback.json)).
  This agent-written plumbing record is **not** a human correctness label.
  Microsoft browser login and the real public ask/expand/label flow remain
  unverified; the learner deferred that interactive check.
- Final preview images use immutable digests: API
  `sha256:4f8d97e2b6ef9f07c3f39791f89ff6f821043e2216f24afc86e7b1d9a395e0cc`
  (ready revision `--0000003`), UI
  `sha256:32cda10348d29ff2f8b68c19616ebdb013b37d42c2c9758bc00a00db6b82f955`
  (ready revision `--0000001`). UI source attribution is visible over HTTPS.
  Full backend verification: **93 tests passed**, `pip check` clean; UI production
  build/type-check, main/delivery Bicep compilation and actionlint passed.
- Day 19 technical regression: the frozen 30-question probe ran again against the
  live index after deployment and still returned Recall@5 **0.8333** / Recall@10
  **0.8667** ([summary](../evals/day19-recall-summary.json),
  [details](../evals/day19-recall-details.jsonl)). All **93 tests** also passed from
  an isolated archive of the staged source, without uncommitted corpus snapshots
  or the separately edited teaching files. No learner assessment was performed.
- Day 20 implementation: test/build workflow, commit-SHA image tags, separate
  API/UI builds, app revision/readiness checks, and authenticated 5-call smoke gate.
  Scoped delivery identity, resource-scoped grants and API application role exist.
  GitHub OIDC federation is intentionally **disabled** until the `production`
  environment is restricted to `main` and protected by review. GitHub CLI access
  is not authenticated yet; no PR, merge or GitHub-driven deployment is claimed.
  Main and delivery Bicep templates compile; official actionlint 1.7.7 passed
  after checksum verification; Next.js production build/type-check passed.
- Implementation commit `bff572f` was pushed to `month1-week3-rag-delivery` using
  the existing SSH credentials, without GitHub CLI login. Separate teaching-agent
  edits and bulk generated corpus snapshots were left untouched and uncommitted.
  [Compare/open PR](https://github.com/singaltanmay/agentops-docs/compare/main...month1-week3-rag-delivery?expand=1).
  Neither the CLI nor the embedded GitHub browser has an authenticated API/web
  session, so no PR was created. **No merge was performed.**
- Remaining gates: Day 14's failed 30-minute reindex target; the real public
  Microsoft-authenticated ask/expand/label flow and honest feedback collection;
  human Day 16 scorecard and
  consistency check; final measured decision/freeze; GitHub configuration, PR checks,
  deliberate red run, and eventual separately authorized merge-based deployment.
  No learner answers, human scores or reflection have been invented.

### Month 1 / Day 8 — assisted, heading-aware parser implemented — 2026-12-10

- Agent-written factual summary: Day 8 was implemented in guided mode. Unaided
  mastery was not assessed.
- Prerequisite recheck passed before parser work:
  Day 7 redeploy evidence remained valid and Day 6 corpus manifest/Blob baseline
  already reconciled.
- Added [ingestion/parse_corpus.py](../ingestion/parse_corpus.py) with the
  required schema fields: `id, title, section_path, source_url, version, body,
  has_code, has_yaml`. Parsing is heading-aware, preserves fenced code blocks,
  removes YAML front-matter from body, and emits deterministic IDs
  `path#sNNNN`.
- Added focused tests in [tests/test_parse_corpus.py](../tests/test_parse_corpus.py):
  fence-safe heading splits and breadcrumb stack discipline, deterministic
  output and schema shape, and fail-closed behavior on source/manifest drift.
  Initial failures were fixed (Pydantic serialization path, pre-heading split
  handling, drift error normalization). Final result: 3/3 tests passed.
- Full corpus run output:
  - `pages_in`: 396 (matches manifest)
  - `documents_out`: 3,682
  - `skipped`: 0
  - `empty_bodies`: 19
  - output artifacts:
    [data/parsed.jsonl](../data/parsed.jsonl) and
    [data/parsed-report.json](../data/parsed-report.json)
- Independent verification passed by two methods:
  `wc -l data/parsed.jsonl` = `3,682` and an independent raw-tree heading
  estimator (ignoring headings inside code fences) also = `3,682`.
- Debuggability smoke check passed (3 deterministic samples): each parsed record
  resolved its source page and `section_path` headings from the raw Markdown
  alone, satisfying the Day 8 traceability property.
- Day 8 technical checkpoint is complete with assistance; project left running.
  Chunking/index decisions are not part of this checkpoint and remain for Day 9.

### Month 1 / Day 10 — assisted, probe scoring baseline complete — 2026-12-11

- Agent-written factual summary: the Day 10 baseline probe evaluation was run in
  guided mode after Day 9 indexing succeeded. Unaided mastery was not assessed.
- Probe-set artifact remained fixed at
  [evals/probe-v1.jsonl](../evals/probe-v1.jsonl) with 30 rows and the required
  category mix. The scorer was extended to support
  `acceptable_chunk_ids` while preserving `expected_chunk_id` and the existing
  parent/section fallback behavior.
- Added focused scorer tests in
  [tests/test_score_recall.py](../tests/test_score_recall.py):
  acceptable-alternative chunk hit behavior and fallback hit behavior.
  Final result: tests passed.
- Cross-config recall runs completed successfully and wrote:
  [evals/recall-summary-a.json](../evals/recall-summary-a.json),
  [evals/recall-summary-b.json](../evals/recall-summary-b.json),
  [evals/recall-summary-c.json](../evals/recall-summary-c.json),
  [evals/recall-summary-d.json](../evals/recall-summary-d.json), plus combined
  table [evals/recall-summary-all.json](../evals/recall-summary-all.json).
- Measured results (rows=30 for each):
  - A `heading_800` (3771 chunks): Recall@5 0.8333, Recall@10 0.8667
  - B `heading_400` (4330 chunks): Recall@5 0.8333, Recall@10 0.8667
  - C `fixed_1000_overlap_10pct` (5746 chunks): Recall@5 0.8333, Recall@10 0.8667
  - D `fixed_500` (9066 chunks): Recall@5 0.8333, Recall@10 0.8667
- Miss pattern snapshot for config A details: 4 misses at top-10
  (`probe-010`, `probe-027`, `probe-029`, `probe-030`), mostly `how_to`
  prompts. This is diagnostic evidence, not a final retrieval verdict.
- Day 10 checkpoint is complete with assistance. Next optimization work is
  probe-quality hardening (multiple acceptable chunks and less heading-macro
  dependence), then rerun comparisons.

### Month 1 / Day 11 — assisted, integrated vectorization head-to-head completed — 2026-12-11

- Agent-written factual summary: Day 11 was executed in guided mode. Unaided
  mastery was not assessed.
- Step 1 complete: Search Free→Basic upgrade deployed via IaC (`searchSku=basic`)
  as `day11-search-basic`. New service:
  `srch-agentops-dev-basic-n6427cwl3zfzo` (running, 1 replica, 1 partition,
  local auth disabled). Free service remains present by design for migration safety.
- Enabled managed identity on the Basic Search service and granted scoped roles
  for integrated vectorization:
  - Search MI → Storage Blob Data Reader (storage account scope)
  - Search MI → Cognitive Services OpenAI User (OpenAI account scope)
- Step 2 complete (20-page subset):
  - Created subset container `corpus-day11-subset` with 20 pinned manifest pages.
  - Built data source + skillset (SplitSkill + AzureOpenAIEmbeddingSkill) +
    index projections + indexer on Basic Search.
  - Subset indexer `day11-subset-indexer` succeeded with itemsFailed=0 and no
    warnings/errors.
- Step 3 complete (full corpus):
  - Full corpus was re-uploaded and re-verified (396 files, 3,867,084 bytes)
    after discovering the container had become empty during migration work.
  - Full indexer `day11-full-indexer` succeeded with 0 failed items and no
    warnings/errors on the main run.
- Reconciliation evidence written to
  [data/day11-integrated-vectorization-report.json](../data/day11-integrated-vectorization-report.json):
  - subset: 20 source pages; integrated items_processed=201 vs parser docs=184
    (delta +17, boundary/skill split differences)
  - full: 396 source pages; integrated items_processed=3951 vs parser docs=3682
    (delta +269, expected geometry differences)
- Day 11 objective is complete with assistance: integrated-vectorization path is
  runnable and reconciled against parser outputs with explicit deltas.

### Month 1 / Day 12 — assisted, mixed review checkpoint completed — 2026-12-11

- Agent-written factual summary: Day 12 review checks were executed in guided
  mode while the learner was unavailable. Unaided mastery was not assessed.
- Step 1 (mixed check) was recorded as an evidence-based score sheet artifact:
  [evals/day12-mixed-check.json](../evals/day12-mixed-check.json), with KC-01
  through KC-07 marked `learning` / `fragile` / `mastered` from observed
  project evidence rather than self-report.
- Step 2 (old checkpoints rerun) passed:
  - Day 5 authenticated deployed smoke passed against current app FQDN
    (`200/200` authenticated requests; `401/401` missing/malformed token checks).
  - Day 10 scorer rerun passed on current winning index state
    (`rows=30`, `Recall@5=0.8333`, `Recall@10=0.8667`) and wrote
    [evals/recall-summary-day12-check.json](../evals/recall-summary-day12-check.json).
- Step 3 (one debt) closed: stale smoke-rerun URL in
  [README.md](../README.md) was updated to the current deployed app FQDN so the
  documented rerun command matches live infrastructure.
- Step 4 (Week 3 preview diagnostics) remains explicitly unassessed because the
  learner was unavailable; this is captured as `UNASSESSED` in the Day 12 sheet.
- Day 12 technical review objective is complete with assistance.

### Month 1 / Day 13 — assisted, embedding A/B decision recorded — 2026-12-11

- Agent-written factual summary: Day 13 was executed in guided mode. Unaided
  mastery was not assessed.
- Step 1 complete (winning config indexed with 3-large):
  [data/index-config-a-large-report.json](../data/index-config-a-large-report.json)
  confirms `heading_800` chunks indexed on Basic Search with
  `text-embedding-3-large` at 3072 dimensions:
  `3771 / 3771 / 3771` (chunks uploaded/index count), 836,157 embedding prompt
  tokens, estimated embedding cost `USD 0.119570`, duration `6511.954s`.
- Step 2 complete (engineer-style comparison): large-model recall scoring wrote
  [evals/day13-recall-summary-large.json](../evals/day13-recall-summary-large.json)
  and [evals/day13-recall-details-large.jsonl](../evals/day13-recall-details-large.jsonl),
  then combined with the Day 10 small baseline into
  [evals/day13-embedding-ab.json](../evals/day13-embedding-ab.json).
  Results:
  - small (`3-small`): Recall@5 `0.8333`, Recall@10 `0.8667`
  - large (`3-large`): Recall@5 `0.8333`, Recall@10 `0.8333`
  - delta (large-small): `0.0000` @5, `-0.0334` @10
- Step 3 complete: published decision record
  [docs/decisions/001-chunking-and-embeddings.md](decisions/001-chunking-and-embeddings.md)
  selecting defaults `heading_800 + text-embedding-3-small (1536-dim)` and
  documenting flip conditions.
- Tooling update to support the A/B run:
  [ingestion/index_config_a.py](../ingestion/index_config_a.py) and
  [ingestion/score_recall.py](../ingestion/score_recall.py) now accept
  `--vector-dimensions`; index reports also expose deployment/dimension/pricing
  inputs for reproducible cost math.
- Day 13 technical objective is complete with assistance. Probe-v1 freeze tag
  remains pending until the next commit point.

### Month 1 / Days 14–16 — in progress — 2026-12-11

- Agent-written factual summary: the learner requested implementation of Days
  14–16. Unaided assessment is not being run.
- Local retrieval harness added in
  [ingestion/compare_retrieval.py](../ingestion/compare_retrieval.py), with
  category Recall@10, p50 query latency, target-chunk validation, and vector,
  BM25, hybrid, and optional semantic modes. Focused offline tests are in
  [tests/test_compare_retrieval.py](../tests/test_compare_retrieval.py).
- Search index schema now carries a semantic configuration, and the IaC
  semantic-ranker setting uses the Free plan rather than billable Standard.
  The Day 16 lesson and budget reference were corrected to describe the Free
  plan's fail-closed allowance and explicit Standard billing choice.
- Day 15's 60-row [probe-v2.jsonl](../evals/probe-v2.jsonl) is locally built and
  validated against all selected chunk IDs, with category counts
  `24/16/12/8` and 15 newly issue-title-sourced phrasings. The original
  probe-v1 artifact remains unchanged; two duplicate generic prerequisite
  questions are clarified only in probe-v2.
- Day 16's bounded answer generator and blind scorecard preparation are
  implemented in
  [ingestion/generate_answer_scorecard.py](../ingestion/generate_answer_scorecard.py).
  It samples 30 questions proportionally across categories, runs two selected
  retrieval modes, caps answer output at 180 tokens, records token/cost
  estimates, and separates the hidden mode key from the scorecard. No human
  answer scores have been invented.
- No cloud index was deleted or created and no Search/OpenAI experiment was
  run. The existing Search Basic service is in the active subscription; Day 14
  requires a fresh 3,771-chunk small-model index (historical input was 836,157
  tokens; estimated embedding cost about USD 0.02) and current 10k TPM makes
  the lesson's 30-minute target infeasible without a quota change. Cloud
  execution is pending specific approval.
- Day 15's live retrieval comparison and Day 16's answer generation, human
  scoring, and decision record remain to be completed and verified. Existing
  dirty worktree was preserved; no commit/tag was created. Full offline test
  suite passed (72 tests); Bicep build/lint and probe-v2 regeneration passed.

### Month 1 / Day 9 — assisted, multi-config indexing pipeline completed — 2026-12-11

- Agent-written factual summary: Day 9 implementation and cloud index ingestion
  were completed in guided mode. Unaided mastery was not assessed.
- Four chunking artifacts were generated and retained in
  [data/chunks/](../data/chunks), with deterministic hashes recorded in
  [data/chunk-experiment.json](../data/chunk-experiment.json):
  `heading_800`, `heading_400`, `fixed_1000_overlap_10pct`, and `fixed_500`.
- Implemented and stabilized Day 9 ingestion/index runner in
  [ingestion/index_config_a.py](../ingestion/index_config_a.py):
  adaptive upload batch downshift on transport resets, per-batch Search token
  refresh, embedding pacing helper for TPM-aware throttling, and search-safe
  index key handling (`doc_key` as URL-safe base64 of `chunk_id`).
- Added focused tests in
  [tests/test_index_config_a.py](../tests/test_index_config_a.py) for
  upload retry/downshift behavior, token-provider invocation, safe-key behavior,
  and pacing helper output. Final targeted suites passed.
- Root-cause sequence observed and resolved during live runs:
  1. Transport resets on Search upload (`connection reset by peer`) →
     adaptive upload retries.
  2. Search 403 on upload after redeploy →
     restored scoped RBAC grant (`Search Index Data Contributor`) for the
     signed-in user at Search-service scope.
  3. Search key validation failures for path-based IDs →
     switched to encoded `doc_key` key field while preserving original
     `chunk_id` as searchable/filterable content field.
- Successful Day 9 runs wrote
  [data/index-config-a-report.json](../data/index-config-a-report.json):
  - chunks_in/documents_uploaded/index_count: 3771 / 3771 / 3771 (reconciled)
  - embedding_prompt_tokens: 836,157
  - embedding_cost_estimate_usd: 0.018395 (at documented price assumption)
  - duration_seconds: 6482.045
- Additional config runs in reusable index `agentops-day09-eval`:
  - B [data/index-config-b-report.json](../data/index-config-b-report.json):
    4330 / 4330 / 4330, 836,017 tokens, USD 0.018392, 6387.397 s
  - C [data/index-config-c-report.json](../data/index-config-c-report.json):
    5746 / 5746 / 5746, 889,771 tokens, USD 0.019575, 6737.031 s
  - D [data/index-config-d-report.json](../data/index-config-d-report.json):
    9066 / 9066 / 9066, 843,102 tokens, USD 0.018548, 6154.477 s
- Search Free quota could not hold multiple large indexes at once
  (`Storage quota has been exceeded`). The practical Day 9 pattern was:
  index one config → score → replace index for next config.
- Day 9 technical checkpoint is complete with assistance.

### Month 1 / Day 7 — assisted, clean redeploy gate passed — 2026-12-10

- Agent-written factual summary: the gate was executed in guided mode and
  technical checks passed. Unaided mastery was not assessed.
- Preflight before destructive action: latest commit
  `fe849b4ec65f64135a3f01d1f6f74de61fc792e0` was pushed to `month1_week1`;
  Day 6 blob evidence still held (`396` files, `3,867,084` bytes, verified
  receipt hash match). Subscription remained enabled.
- Step 1 (destroy): `rg-agentops-dev` delete started at
  `2026-12-10T18:09:39Z` and completed at `2026-12-10T18:30:53Z` (about
  21m14s). No portal edits were used.
- First clean bootstrap attempt failed in ARM validation with
  `FlagMustBeSetForRestore` on `aoai-agentops-dev-n6427cwl3zfzo` because the
  just-deleted account name was still in provider soft-delete state. Retry of
  the same code-based deployment flow then succeeded once deletion settled.
- Step 2 (one-command entry point from code): new group created in Central
  India, Bicep build/lint ran, and `day07-bootstrap` deployment succeeded with
  `deployHosting=true`. ACR build `cu1` published immutable image digest
  `sha256:61ec1cf0e25971091bc3735d19fb54b15a04504c8a62775e8cb5a9a0de287ede`.
  `day07-redeploy` succeeded with dynamic ingress gated by JWT auth.
- Step 3 (fresh skeleton verification): new URL
  `https://ca-agentops-dev-n6427cwl3zfzo.kindsand-4af2cd79.centralindia.azurecontainerapps.io`
  passed independent smoke with delegated caller token over stdin only:
  first request 200 (7,550 ms wall, 6,600 ms model); warm repeat 200
  (1,865 ms wall, 1,160 ms model); both `gpt-4.1-mini-2025-04-14`,
  57 input / 32 then 31 output tokens, finish `stop`, cached 0. Missing and
  malformed tokens returned 401/Bearer. Health returned exact 200 payload.
- Zero-key check: repository grep found no `AZURE_OPENAI_API_KEY` or
  `OPENAI_API_KEY` references in tracked `.py`/`.md` files. Runtime env names
  show managed-identity settings and auth gate variables only; no model key env.
- Fresh environment read-back matches expected project topology: ten resources
  (Storage, Key Vault, Log Analytics, App Insights, Search Free, OpenAI,
  user-assigned identity, ACR Basic, Container Apps environment, API app) with
  app image pinned by digest and scale bounds min 0/max 1.
- Spend snapshot: budget remains INR `10,000`; currentSpend and Month-to-Date
  actual both read as about INR `124.43` after retry from one preflight 429.
  Cost data can lag; this is evidence, not an invoice. Week 1 gate target
  `<$5` is satisfied by the visible figure at current FX, with lag caveat.
- Day 7 gate technical objective is complete with assistance. Project remains
  deployed. No teardown cleanup, unaided probe evidence, or mastery claim.

### Month 1 / Day 6 — assisted, local and Blob corpus verified — 2026-12-09

- Agent-written factual summary: resumed in guided mode; unaided mastery was
  not assessed. Local preparation and the separately approved cloud checkpoint
  are technically complete. Earlier approval blockers were resolved below.
- Azure CLI read-back verified the enabled Visual Studio Enterprise subscription
  and the ten existing resources in `rg-agentops-dev`. Container Apps reports
  running status with min 0 / max 1 replicas; this is configuration evidence,
  not a successful live API checkpoint.
- All 41 existing tests passed, including compiled Bicep controls; `pip check`
  reported no broken requirements. A pre-existing FastAPI/Starlette test-client
  deprecation warning remains.
- Cost Management returned INR 113.770978751909 month-to-date actual project
  cost. The monthly budget remains INR 10,000; its separate current-spend
  snapshot was INR 112.0384357666762. These potentially lagging snapshots do
  not establish remaining subscription credit or a hard spending cap.
- Keyless Blob listing with the signed-in CLI identity failed for insufficient
  data permissions. No account keys, permission changes, or uploads were used.
- Approval was unavailable, so no billable live smoke, Blob data-role grant,
  upload, paid upgrade, or new cloud resource was attempted. GitHub CLI was not
  signed in; public read-only Git and official web sources sufficed for local
  preparation without requesting a token.
- Prepared an ignored shallow, sparse `kubernetes/website` checkout on
  `release-1.36`, pinned to `1de955ebabe7e17da1ebb4f582635491227f4157`.
  Concepts and Tasks contain 396 Markdown files (176 + 220), 283 files with
  code fences, 158 with explicit YAML fences, and 3,867,084 Markdown bytes.
  `_index.md` files are included; four image assets are excluded.
  Exact local paths match the pinned Git tree. An independent Git tree count
  confirmed the scope; the lesson's approximate 1,000-page estimate was high.
- Checked the pinned root LICENSE: CC BY 4.0, not the course's earlier
  CC BY-SA 4.0 assumption. Corrected the directly related lesson/resource text;
  the corpus card records source attribution, license link, and unchanged raw
  source status.
- Added `ingestion/prepare_corpus.py`, `data/corpus-manifest.json`, and
  `data/README.md`. The standard-library inventory records per-file SHA-256,
  sizes, fence flags, source pin, and license hash; wrong pins, dirty checkouts,
  changed licenses, symlinks, and missing source paths fail explicitly.
- Four focused corpus tests passed. Repeating the actual inventory took
  0.203 seconds and reproduced manifest SHA-256
  `517f713da6a0b33abbb3674ab8060d5e649a8dbfd66056b217b8d4a01532a54b`.
  This measures local inventory only, not cloning, upload, or indexing.
- Approved follow-up: the learner explicitly approved the live smoke and the
  container-scoped Blob role. Rechecked the active subscription and deployed
  JWT configuration/digest, min 0 / max 1, and Standard_LRS storage with shared
  key access disabled immediately before acting.
- The independent public HTTPS smoke passed with the delegated API token
  transported in memory over stdin, never printed or persisted:
  - First request: 200, 34,929 ms HTTPS wall, 6,917 ms model call,
    57 input / 32 output / 89 total tokens.
  - Repeat: 200, 1,811 ms HTTPS wall, 1,088 ms model call,
    57 input / 31 output / 88 total tokens.
  - Both used gpt-4.1-mini-2025-04-14, zero cached tokens, nonempty output,
    and stop finish reason. No zero-replica observation preceded these
    requests, so this is not verified cold-start evidence.
  - Exact public health passed; missing/malformed tokens returned 401/Bearer.
- Created the approved Storage Blob Data Contributor assignment
  `d88846e0-6dc3-42d5-be95-9143d03c81ea` for the signed-in CLI identity at the
  existing `corpus` container scope only. Actual keyless Blob listing now
  succeeds with zero blobs; container read-back shows no public access.
  The corpus card records the full assignment ID and targeted revocation
  command. No storage keys, broader grants, or app-role changes were used.
- Current public Central India General Block Blob v2 Hot LRS prices were read
  from the Retail Prices API: INR 1.8582/GB-month first tier, INR 5.11/10,000
  writes or listings, INR 0.4088/10,000 reads. The planned 396 writes plus
  396 verification reads are approximately INR 0.219 before extra operations,
  tax, or transfer; monthly corpus capacity is less than INR 0.01.
- Upload follow-up: the learner explicitly approved the remaining upload.
  Immediately rechecked the enabled subscription, existing Central India
  StorageV2 Standard_LRS account with shared keys disabled, and zero-blob
  container baseline. The manifest hash remained unchanged.
- Added `ingestion/upload_corpus.py` and three focused verification tests.
  The approved initial-load command revalidates the source manifest and private,
  empty target; uploads only scoped Markdown as block blobs without overwrite,
  with transport MD5 checks and source commit/license/attribution metadata;
  and downloads every file into a temporary directory for independent SHA-256
  verification. Partial receipts are explicit and errors exit nonzero without
  automatic cleanup or success-shaped results.
- All seven corpus tests passed together. Verification rejects equal counts
  with wrong paths, unexpected downloaded files, same-size content corruption,
  incorrect provenance metadata, and missing ETags.
- Actual upload and full read-back passed: 396 blobs, 3,867,084 bytes; exact
  remote/local path sets, sizes, downloaded SHA-256 values, source commit,
  license and attribution agree. Final remote inventory including ETags
  was unchanged during verification.
- `data/corpus-blob-receipt.json` records verified status, per-blob paths,
  hashes/ETags, and the original manifest SHA-256
  `517f713da6a0b33abbb3674ab8060d5e649a8dbfd66056b217b8d4a01532a54b`.
  Verification finished at 2026-12-09T19:59:57.663754+00:00; measured script
  wall time was 198.567 seconds including preflight, upload, full download,
  hash checks, and final listing. Temporary downloads were cleaned up.
- Keep decision: retain this pinned corpus as the reproducible ingestion
  baseline; no fallback was needed. Transaction/storage costs remain estimates,
  not a reconciled invoice. No Search indexing, embedding call, connected RAG,
  unaided mastery, commit, push, teardown, or cloud cleanup is claimed.
  Next: Day 7 reproducibility checkpoint; do not perform destructive teardown
  without explicit approval.

### Month 1 / Day 5 — in progress — 2026-11-06

- Agent-written factual evidence; unaided assessment was not requested.
- Rechecked Day 4 with a real keyless embeddings request: HTTP 200, 1,536
  dimensions, six prompt tokens.
- Implemented the FastAPI walking skeleton: exact health response and bounded
  completion requests, server-controlled prompt/model/limits, explicit errors,
  shared SDK client/credential lifetime, and per-process concurrency guard.
  Extracted the existing endpoint validator into a shared app module; the
  embeddings script retains the same validation behavior.
- All 22 unit tests passed, including the nine Day 4 tests; `pip check` passed.
  Initial tests caught request-state versus application-state wiring, corrected
  before live verification. Starlette emits a non-failing deprecation warning
  for its currently supported httpx test-client integration.
- Actual local HTTP verification: health 200/exact JSON; two completions from
  gpt-4.1-mini-2025-04-14, each 57 input / 32 output tokens, 89 total, cached 0.
  Curl wall times 2,667 / 741 ms; model-call times 2,601 / 723 ms.
  This proves developer Entra authentication, not Azure runtime identity or
  cloud cold-start latency. The temporary local server was stopped.
- Prepared a non-root Dockerfile and restricted build context. Docker daemon
  access is denied; no image build or container execution is claimed.
- Priced ACR Basic and Container Apps Consumption from current public Central
  India INR meters; scenarios and limitations are in the README checkpoint.
  Hosting cost/exposure approval is pending. No new Azure resources, runtime
  role grants, or App Insights instrumentation have been deployed.
  The approval form could not obtain a user decision; the safe default was
  local-only, not inferred permission to create paid resources.
- Final local checks: Python compilation, whitespace validation, related local
  documentation links/anchors, and the targeted lesson key-pattern scan passed.
  The scan found no matches (exit 1), not an operational scan failure or a
  comprehensive secret audit.
- Continued local implementation while provisioning remained unapproved:
  gated the cumulative Bicep hosting module behind default-false `deployHosting`;
  fixed Basic registry/Consumption-only environment, one IPv4 /32 ingress rule,
  0..1 replicas at 0.25 vCPU / 0.5 GiB, port-8000 health probes, explicit
  user-assigned identity, immutable image-digest deployment, and scoped image
  pull/telemetry grants. Console/system logs use diagnostic settings targeting
  the existing workspace, without workspace-key retrieval.
- Added keyless request tracing using FastAPI's native provider integration
  and the pinned Azure Monitor exporter (prerelease 1.0.0b59).
  In-memory export tests verify SERVER request spans and token attributes,
  exclude health probes, and check that valid/invalid prompt bodies, answer
  text, and supplied authorization/private headers do not appear in traces.
  No live telemetry was exported and no telemetry role was granted.
- All 31 tests passed, including six compiled-hosting-control checks; dependency
  consistency and source compilation passed. Azure non-creating validation
  passed for both default and hosting-bootstrap configurations. The bootstrap
  preflight used documentation IP 203.0.113.1 only, not an approved ingress IP.
  Read-back confirmed seven existing project resources and no hosting creation.
- Rechecked final API source with real local HTTP: health exact/200; completion
  gpt-4.1-mini-2025-04-14, 57 input / 31 output tokens, 88 total, cached 0,
  2,082 ms model-call time. The temporary listener was stopped.
- Saved resource-specific teardown commands and the additional telemetry-grant
  cleanup requirement. Default-false gates do not remove resources from prior
  incremental deployments.
- Remaining: approve scope and ingress policy; build/push the image, deploy
  with the Day 4 identity and bounded scaling, verify HTTPS completions without
  caller Azure credentials, trace them in App Insights, and measure cloud
  cold/warm latency. Day 5 is not complete.
- No commit or push was requested. Prior instructor and infrastructure edits
  were preserved.

### Month 1 / Day 5 — cloud follow-up, still in progress — 2026-11-07

- After the priced hosting scope and repeated explicit instructions to finish
  deployment, proceeded within that specific scope; approval forms themselves
  did not return approval. Basic ACR, Consumption environment/app and two
  scoped runtime grants were deployed successfully. No paid SKU upgrades.
- ACR `cu1` succeeded and its immutable image was deployed. Live read-back
  verified identity-based image pull, HTTPS, one /32 ingress restriction,
  0.25 vCPU / 0.5 GiB, min 0/max 1, four app roles and six project descendant
  role assignments. Model versions/capacities, Search Free and keyless
  OpenAI/Application Insights controls were preserved.
- A cleared-environment HTTP client inside the deployed container returned a
  real completion: gpt-4.1-mini-2025-04-14, 57 input / 33 output tokens, total
  90, model-call latency 2,818 ms. The controller assertion subsequently
  failed on a shell-prompt-prefixed response marker; the successful response
  was not rerun just to hide that harness error.
- Actual `AppRequests` ingestion independently confirmed success/200 at
  2026-11-07T00:15:43.748579Z with the same model, tokens and latency.
  This proves deployed managed-identity inference and authenticated telemetry
  ingestion over internal HTTP, not external HTTPS.
- Public HTTPS attempts returned plain 403. Repeated IP discovery returned
  differing IPv4 addresses here and from ACR; no broad ingress was added.
  ACR `cu2` failed on multiline command transport; corrected structured `cu3`
  pulled the image but failed its stable-IP precondition before API access.
  HTTP diagnostics were enabled; no HTTP rows appeared during bounded checks,
  so the denying gateway remains unproven. Resource-specific log tables have
  no `_CL` suffix. Paths/query strings and forwarded IPs require care.
- Temporarily raised min replicas for the authorized console test, then
  restored 0. Registry remains billable; no valid public cold/warm result.
- Implemented optional API JWT authentication: exact tenant/issuer/audience,
  allowed user, delegated scope, signature and lifetime checks. Partial auth
  configuration fails startup. Rejections never call the model; the caller
  token is not forwarded to OpenAI. Health remains application-public.
- Created a credential-free Entra API registration/service principal and
  `access_as_user` scope, with Azure CLI preauthorized. No secrets/certificates
  or additional Azure RBAC grants. Token acquisition failed with AADSTS65001;
  human interactive sign-in/consent is required. The waiting process was
  stopped; no token was obtained and consent was not bypassed.
- All 37 tests and `pip check` passed, including real RSA JWT tests, existing
  API/trace/embedding behavior and compiled auth/ingress controls. ACR `cu4`
  built the JWT-capable image:
  `sha256:1d394716d9999ae9fa2a3625b969394db0129018a25a13109a8eb130e8e1e9c8`.
  It is not deployed; JWT mode and dynamic ingress remain unactivated.
  Non-creating Azure validation passed with its auth configuration and /32
  retained; this does not verify live authorization.
- Remaining: human consent, safe authenticated image rollout before any
  network relaxation, external caller rejection/success, observed-zero
  cold/warm measurements and matching public-flow telemetry. This is an
  explicitly authenticated alternative, not the original anonymous checkpoint.
  No assessment/mastery, commit, push or teardown was performed.

### Month 1 / Day 5 — assisted, authenticated checkpoint — 2026-11-07

- Resolved the earlier token blocker through a normal Azure CLI retry:
  API-scope token acquisition succeeded without interactive prompting or any
  consent-grant operation. The exact cause of the earlier AADSTS65001 resolving
  is unproven; consent was not bypassed. The actual Entra token passed all
  configured signature/issuer/audience/tenant/user/scope/lifetime checks.
- `day05-caller-auth` deployed the JWT-capable `cu4` image while retaining /32.
  Live health returned 200, missing/malformed caller credentials returned 401
  with Bearer challenges, and an authorized internal completion returned
  57 input / 32 output tokens, cached 0, model latency 2,939 ms.
  One positive console harness failed before verified output; correcting
  terminal framing produced the successful result. Console echoes were
  disabled, token transport used stdin, and failure output was withheld.
- Only after this live gate verification, `day05-authenticated-ingress` enabled
  dynamic-network HTTPS behind JWT enforcement. This is an explicit
  authenticated alternative, not the original anonymous-caller checkpoint.
- Observed zero replicas for revision `--0000011` at
  2026-11-07T00:49:12.139845Z. No health request preceded the measured completion.
  The independent stdlib HTTPS client had a cleared environment, no Azure SDK
  context, and only the delegated API token on stdin:
  - Cold: 200, wall 24,388 ms, model-call 2,871 ms.
  - Warm: 200, wall 1,563 ms, model-call 901 ms.
  - Both: gpt-4.1-mini-2025-04-14, 57 input / 32 output / 89 total tokens,
    cached 0, nonempty answer and stop finish reason.
  - Exact public health: 200/`{"status":"ok"}` after completion measurements.
  - Missing and malformed tokens: 401/Bearer, not successful model requests.
- Actual AppRequests rows match public successes at 00:49:33.449002Z and
  00:49:37.142101Z, including model/token/latency values. The two public 401 rows
  at 00:49:39.464731Z and 00:49:40.118873Z have no model/token attributes.
  Rejected paths also have unit coverage asserting no model calls.
- Final live control checks passed: immutable `cu4` digest, exact caller
  tenant/user/client settings, managed-identity runtime and registry pull,
  HTTPS, min 0/max 1, 0.25 vCPU/0.5 GiB, four app-scoped roles, six project
  descendant assignments, ten resources, Search Free, pinned model versions,
  capacity 10/NoAutoUpgrade and disabled OpenAI/Insights local auth.
  Verification harness fixes compared ARM IDs case-insensitively and used the
  group-scoped REST role collection rather than incompatible CLI filters.
- All 41 tests and pip consistency passed. The reusable smoke has bearer-stdin
  mode and tests for token non-disclosure, invalid input, bad responses and
  unexpected authorization success. README records exact evidence, safe rerun,
  costs, guarded deployment defaults, and targeted cleanup.
- Day 5 is technically complete with assistance under the documented
  authenticated adjustment. No unaided assessment/mastery, commit, push or
  teardown was requested/performed. Registry charges continue at app scale zero.

### Month 1 / Day 4 — assisted — 2026-11-06

- Prerequisite: both Day 3 model deployments were `Succeeded`, with exact pinned
  versions. Expected subscription remains enabled/default; project scope was
  checked before deployment.
- Scope adjustment: official Search prerequisites require Basic or higher for
  outbound managed identities. Kept Free, deferred Search-to-Blob and
  Search-to-OpenAI permissions, and revised the lesson accordingly. No paid
  resources or unsupported Search identity were created.
- Built: reusable application user-assigned identity, created before the app so
  Day 5 can attach it. App roles: OpenAI User on this OpenAI account and
  Search Index Data Reader on this Search service. Optional developer user
  roles: OpenAI User on the account and Key Vault Reader on the vault.
  Role assignment names are deterministic; runtime identity dependencies are
  symbolic and principal types explicit. No app Owner/Contributor or Blob
  grants; no changes to the learner's inherited subscription roles.
- Authorization lesson: vault metadata initially returned `ForbiddenByRbac`
  despite the learner's subscription Owner role. After scoped metadata Reader
  assignment, secret and key inventories each returned 0; no values retrieved.
- Deployment: Bicep build/lint and Azure validation passed. What-if
  could not resolve app-role names from runtime principal references, both
  before and after deployment; those two assignments remain `Unsupported`.
  Developer grants show `NoChange` / `NoEffect` principal-type metadata.
  Full preview coverage is not claimed.
  `day04-access` and `day04-access-repeat` both succeeded. Live verification
  found exactly the four expected principal/role/resource-scope tuples and
  principal types, no extra grants in the group, no app subscription/RG roles,
  seven top-level resources, and preserved Search Free/OpenAI keyless settings.
- Python: created isolated `.venv` and pinned Azure Core 1.41.0, Azure Identity
  1.27.0, and OpenAI 2.54.0 in requirements.txt. Saved the embeddings smoke
  script and focused unit tests; no global Python installation was changed.
  All nine tests passed and `pip check` found no broken dependencies. Tests
  cover the exact dimension, nonfinite values, response count/index/status,
  endpoint validation, credential wiring, and explicit error reporting.
- Keyless evidence: `AZURE_TOKEN_CREDENTIALS=AzureCliCredential` selected the
  CLI-backed credential within DefaultAzureCredential. One real request
  returned HTTP 200, `text-embedding-3-small`, exactly 1,536 finite vector
  values, and 6 prompt tokens. No bearer token/vector contents printed or
  saved; SDK retries disabled. This proves developer Entra access, not yet
  application managed-identity inference.
- Negative verification: the lesson's key-pattern scan across app/, ingestion/,
  and infra/ returned exit 1 with no matching files. The check explicitly
  distinguishes no matches from scan errors; it is not a comprehensive secret
  audit. Vault metadata inventories each returned zero.
- Assessment: not requested. Day 4 is technically complete with assistance under
  the documented Free-tier adjustment; no unaided mastery or Search outbound
  access is claimed. Next: Day 5, attach the identity and verify the walking
  skeleton from its actual runtime. Source changes remain uncommitted.

### Month 1 / Day 3 — assisted — 2026-11-06

- Decision: learner approved GPT-4.1 mini as the replacement for rejected
  GPT-4o mini. Verified East US quota before creating resources; account
  `aoai-agentops-dev-n6427cwl3zfzo` uses S0 with API keys and dynamic throttling
  disabled. Existing resources remain in Central India; Global Standard
  inference is not restricted to the account region.
- Built: OpenAI module with pinned `gpt-4.1-mini` version `2025-04-14`
  (GlobalStandard) and `text-embedding-3-small` version `1` (Standard).
  Both capacity defaults are 10 with min/max 10..30 at entry/module boundaries.
  Model creation is serialized within the account; both use `NoAutoUpgrade`.
- Verification: warning-free Bicep build/lint, full Azure validation, and
  two complete deployments (`day03-ai`, `day03-ai-repeat`) succeeded.
  Independent read-back passed 28 checks covering exact model names/versions,
  provisioning states, SKUs, capacity 10 and actual token limit 10,000/60 seconds
  for each; account endpoint/authentication; six top-level project resources;
  and preserved Search Free, Day 2 controls, INR 10,000 budget and six alerts.
- Guardrails: compiled entry/module schemas enforce the exact capacity bounds.
  Azure validation rejected chat and embedding capacity 9 and 31. No negative
  test resources were deployed.
- Preview: Day 2 resources and the OpenAI account show `NoChange`; model
  currentCapacity/default raiPolicyName and Search endpoint produce
  provider-returned-field deletion deltas. Repeated deployments preserve
  the verified values; zero preview drift is not claimed.
- Cost: East US public retail rates verified at USD 0.40 input / 1.60 output
  per million chat tokens and USD 0.022/million regional embedding tokens.
  Example 10k questions at 2,500 input + 400 output tokens costs USD 16.40,
  not the original USD 6.15. No inference workload or judge was started.
  Earlier empty cost rows/unavailable forecast remain reporting limitations,
  not evidence of zero bill; credit balance was not refreshed.
- Lifecycle: Azure's published schedule lists GPT-4.1 mini as deprecated,
  retiring 2027-04-14. This subscription accepted both actual deployments.
  Review monthly and migrate before retirement; version pinning does not
  extend support.
- Documentation: current generator references and cost assumptions updated;
  same-model judge independence/strength must not be assumed after this change.
  Prior `in progress` evidence below is historical, not the current blocker state.
- Assessment: not requested. Day 3 technical verification is complete with
  assistance, not mastered. Inference, embedding dimensions, and application
  authorization have not been tested; Day 4 is managed identity + scoped RBAC.
  Model-related source/documentation changes are saved locally; no commit
  or push is claimed for this follow-up.

### Month 1 / Day 3 — in progress — 2026-11-06

- Git preference: learner requested the established identity for every commit.
  Set global `user.name` and `user.email` to the identity used in the latest
  repository commits; `git var GIT_AUTHOR_IDENT` confirmed it resolves correctly.
- Prerequisite: expected subscription enabled/default, Day 2 deployment
  `Succeeded`, workspace retention 31 days and cap 1 GB/day. No existing Search
  services were found; existing AI accounts outside the project were untouched.
- Built: Search module using management API 2025-05-01, wired into the full
  template. Free/basic allow-lists exist at both boundaries. SKU is part of the
  service name because Free-to-Basic requires a new service and migration,
  not an in-place upgrade. Default remains Free; no paid tier was deployed.
- Live evidence: `day03-search` and `day03-search-repeat` both succeeded using
  the final full template. Sixteen independent read-back checks passed:
  both deployment states; five top-level resources with no OpenAI account;
  Central India location; Search Free, one replica/partition, provisioning
  state, disabled API keys and semantic ranker, endpoint, single subscription
  Free service; preserved storage, vault, workspace, App Insights, and budget
  controls. Build/lint pass without warnings. Azure rejects Search Standard,
  and compiled entry/module schemas restrict Search to free/basic.
- Preview: all Day 2 entries report `NoChange`. Search has one provider-returned
  endpoint deletion delta because that field is omitted from the template;
  repeated deployments preserve the endpoint. Zero preview drift is not claimed.
- Blocker: the model catalog lists `gpt-4o-mini` 2024-07-18 and
  `text-embedding-3-small` 1 in East US. However, Azure template validation
  rejected new chat deployment with `ServiceModelDeprecating`. Mini global
  quota is also zero in East US, East US 2, and Sweden Central; West US 2
  lists neither model. Central India did not list the embedding model.
- Response: removed the rejected OpenAI configuration, kept the full template
  deployable, and did not create an unused account or silently substitute a
  model. No model versions, TPM allocations, inference, or embedding dimensions
  are claimed as deployed/verified. A supported replacement must be approved
  and its quota/pricing/API compatibility checked before resuming the model step.
- Cost review: first project Month-to-Date query returned HTTP 429; retry
  returned no charge rows, so no top-cost resource is available. This is not
  proof of zero spend. Forecast failed with `FailedDependency` / empty cost
  training data; forecast remains unavailable. Credit balance not refreshed.
- Assessment: not requested. Day 3 remains `in progress` despite the assisted
  Search implementation; completing Search alone does not satisfy its gate.
  README contains deployment/read-back commands and known limitations.

### Month 1 / Day 2 — assisted — 2026-11-06

- Built: `infra/main.bicep` and three modules for Hot LRS Blob Storage with a
  private `corpus` container, Standard RBAC Key Vault, and Log Analytics plus
  workspace-based Application Insights. No secrets, data-plane role assignments,
  application workload, or telemetry clients were created.
- Tooling: prerequisite compile failed because Bicep CLI was missing. Installed
  Bicep 0.48.1 via `az bicep install`; build and lint then passed without warnings.
  Inspected the official Azure Search OpenAI demo's infrastructure layout via
  the public GitHub API after `gh api` reported no local GitHub authentication.
- Verification: Azure template validation returned `Succeeded`; initial what-if
  listed only the intended resources. Deployment `day02-core` returned
  `Succeeded`. A separate read-back passed 17 checks: deployment state, exactly
  four top-level resources, Central India location, storage SKU/tier,
  disabled anonymous/shared-key access, HTTPS/TLS, private container, vault SKU
  and RBAC, workspace SKU, exactly 31-day retention and 1 GB/day quota, workspace
  linkage, Entra-only telemetry authentication, preserved monthly budget and
  six alerts, and continued absence of the tutorial group.
- Negative tests: Azure validation rejected `storageSku=Standard_GRS`,
  `keyVaultSku=premium`, and `logAnalyticsSku=CapacityReservation` because of
  allowed-value constraints. No negative-test deployment was created.
- Repeatability: initial post-deploy what-if exposed provider-default noise.
  Made Blob service/container and Application Insights defaults explicit,
  recompiled/linted and redeployed successfully. Final what-if returned
  `NoChange` for all six entries (four resources plus Blob service/container).
- Cost evidence: public Central India retail rates were queried in INR.
  Billable log ingestion is approximately INR 306.64/GB; 31 billable GB would
  cost approximately INR 9,505.73 before allowances/tax. The daily cap can
  overshoot and stops covered collection, not all spending. No usage workload
  was started. README records resource estimates and reproducible commands.
- Sources: official pinned API references for Storage 2023-05-01, Key Vault
  2023-07-01, Log Analytics 2023-09-01, and Application Insights 2020-02-02;
  Azure Monitor daily-cap guidance, Key Vault RBAC guidance, and Blob anonymous
  access guidance. Live Azure read-back independently checked deployed settings.
- Assessment: not requested. Recorded as `assisted`, not `mastered`, under
  the guided-reading preference in HOW-WE-LEARN.md. No learner reflection or
  unaided competence is claimed; an optional repair probe was not scheduled.
- Git checkpoint: `git diff --check` and local documentation link checks passed.
  The initial commit was blocked because no author name/email is configured.
  On the learner's subsequent push request, SSH access was verified; the identity
  from the two latest commits was selected for per-command Git settings without
  changing repository or global configuration. Use `git log` and `git status`
  to confirm the final commit and remote synchronization.
- Next: Day 3, Azure OpenAI and AI Search Free. Existing subscription resources
  outside the project group were left untouched.

### Month 1 / Day 1 — assisted — 2026-11-06

- Reverification: expected Visual Studio Enterprise Subscription remains
  enabled/default; project group is in Central India and was empty before
  Day 2. Monthly INR 10,000 budget and all six enabled actual/forecast
  notifications remain configured. Tutorial resource group remains absent.
- Local checkpoint: `month1_week1` tracks `origin/month1_week1`; scaffold commit
  `844df0c` exists, and the working tree was clean at session start. Rechecked
  Azure CLI, Docker CLI, Python, Node, Git, and GitHub CLI versions.
- Prior evidence: the 2026-11-03 entry below records the successful sample
  deployment, HTTP checks, and completed cleanup; it was not redeployed.
- Assessment: not requested. Guided progression does not require a quiz or
  learner reflection; Day 1 is technically complete with assistance, not mastered.
  The Docker daemon limitation remains; no local Docker build is claimed.
  Subscription credit balance was not refreshed in this session.

### Month 1 / Day 1 — in progress — 2026-11-03

- Checkpoint: all six toolchain version commands passed: Azure CLI 2.91.0,
  Docker CLI 29.1.3, Python 3.14.4, Node 22.22.1, Git 2.53.0, GitHub CLI
  2.46.0. Python and Node satisfy the lesson minimums.
- Implementation: agent-created scaffold at the existing project repository root
  with `app/`, `infra/`, `ingestion/`, `evals/`, `data/`, secret-file exclusions,
  and a README with a resource table and Azure configuration.
- Workflow correction: moved the initial sibling scaffold into this repository
  per the learner's preference. Week 1, including Day 1, uses local
  `month1_week1`, tracking the existing `origin/month1_week1`; documentation
  and implementation stay together. No push was performed during setup.
- Verification: all five directory placeholders
  exist. `git check-ignore` confirms environment files, local settings, Python
  caches, and Node dependencies are excluded while `.env.example` is allowed.
  `git diff --check` passed for the course tracker change.
- Azure checkpoint: learner completed interactive sign-in. Agent verified
  `az account show` identifies the expected Visual Studio Enterprise Subscription
  as enabled and default. `az account get-access-token` for Azure management
  succeeded; only token expiry was displayed, not the token.
- Credit checkpoint: after learner browser sign-in, agent inspected the
  subscription overview. Offer: MSDN (`MS-AZR-0063P`); currency: INR.
  Starting credit is displayed as INR 12.50K (rounded); the status banner shows
  INR 12,479.94 remaining. Current billing period: 2026-10-10 through 2026-11-09.
  The next cycle is expected on 2026-11-10, inferred from the period end;
  an explicit reset timestamp was not shown.
- Cost controls: the portal offers to remove the spending limit; it was left
  unchanged. Existing subscription resources and usage were observed and left
  untouched. The project budget is set in INR with headroom for subscription-wide
  existing usage; the original $200 credit assumption was not used.
- Resource group: created `rg-agentops-dev` in Central India. Verified
  provisioning state `Succeeded` and zero resources in the new group.
- Budget: created `agentops-monthly-inr`, INR 10,000, calendar monthly,
  2026-11-01 through 2027-10-31. Azure API read-back verified six enabled
  notifications to the signed-in account: actual and forecast thresholds
  50%, 80%, and 100%. Budget alerts do not cap spending. The budget's calendar
  period is not aligned with the subscription's 10th-to-9th billing period.
- Repository checkpoint: use `git status` and `git log` to verify the local
  commit; a persistent Git author identity was not configured during setup.
  The tutorial app worked; its temporary resource group has been deleted and
  confirmed absent. No application or billable resources were created in the
  project group; existing subscription resources were not modified.
- Tutorial preflight: installed Azure CLI `containerapp` extension 1.3.0b5
  (preview). Docker daemon access returned permission denied; Azure CLI help
  documents an Oryx fallback for `az containerapp up --source`. Cloned the
  official FastAPI sample to `/tmp/agentops-fastapi-tutorial` at revision
  `2ecc964` and added the tutorial Dockerfile and `.dockerignore` there.
  Deployment was initially pending approval because it creates a public app and
  chargeable temporary resources; approval has now been given. The group is
  separate from `rg-agentops-dev`, and the cleanup command is
  `az group delete --name web-fastapi-aca-rg --yes --no-wait`.
- Tutorial run: deployed the sample as `web-aca-app` in Central India. The
  first request exposed a dependency/API mismatch: current unpinned FastAPI
  dependencies use Starlette 1.10, while the sample used the older positional
  `TemplateResponse` call. Updated the temporary sample to the request/name/
  context signature, rebuilt, and verified the home page and form response
  (`Hello AgentOps`) both return HTTP 200. Azure confirmed deletion of the
  Container Apps environment and resource group; the temporary local sample
  clone was also removed.
- Assessment: not requested; no baseline, quiz, or unaided mastery claimed.
- Notes: agent-written factual work summary, not a learner reflection.

## Standing routines (evidence lives here too)

- **Weekly:** 15-min cost review vs the month's budget column (ROADMAP.md) + the weekly report (from Month 3: SLOs per path).
- **Friday/consolidation sessions:** mixed mastery gate — KCs are promoted or demoted here, on mixed evidence only.
- **Debt log:** every `assisted` step, fragile KC, and unresolved failure mode, each with a repair date. Closed only with evidence; the single allowed write-off point is Month 6 Week 4, in writing.
- **Reactivation rule:** any gap ≥4 days starts with a reactivation half-day (retrieval since last gate + re-run last two checkpoints) before new material — log it here when it happens.
