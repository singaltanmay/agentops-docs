# Day 3 — Bicep core II — Azure OpenAI + AI Search Free

**Week 1 · Apply · 60 min (light)** · Month 1 — Production RAG

## Current checkpoint — 2026-11-06

Search Free and both model deployments are verified; Day 3 is **assisted**.
The learner approved `gpt-4.1-mini` version `2025-04-14` after Azure rejected
the original `gpt-4o-mini` version `2024-07-18`. Chat uses GlobalStandard and
`text-embedding-3-small` version `1` uses Standard in East US, each at 10k TPM.
Both full deployments succeeded. No inference or unaided assessment is claimed.
See the [implementation checkpoint](../../../README.md#day-3-checkpoint--assisted)
for exact versions, rates, read-back commands, and the 2027-04-14 chat-model
retirement warning.

## Objective
Add an Azure OpenAI resource with gpt-4.1-mini + text-embedding-3-small deployments (low TPM quotas) and AI Search on Free tier, from Bicep — verified by `az cognitiveservices account deployment list` showing both deployments.

## Why this exists
These are the two AI resources everything else calls. Free tier for Search is deliberate sequencing: Basic ($73.73/mo) starts only when the Free ceiling (50 MB, 3 indexes) bites in Week 2 — paying for Week 1 would buy nothing.

## Retrieval warm-up (closed-book, 8–12 min)
1. **Yesterday (Day 2):** state its objective and its verification in one sentence each — from memory, guide closed.
2. **Prediction:** predict the output/behaviour of today's first build step before you run it. Write the prediction down.
3. Tag every answer with a confidence (0–100%) *before* checking. Answers + one-line explanations come after all attempts — a miss on a prerequisite for today changes today's plan now, per the opening routine.

## Prerequisite check
Re-run Day 2's independent verification ("Bicep core I — storage, secrets, monitoring with caps") before starting. If it no longer passes, the environment has rotted — repair it first and compress today's objective; do not stack new work on a broken base.

## Core concept
The OpenAI account supplies an endpoint; its deployments select model versions.
Chat writes answers, while embeddings turn text into vectors for retrieval.
Use yesterday's module pattern with pinned versions and bounded capacity.
Verified East US retail rates are USD 0.40 input / 1.60 output per million
GPT-4.1 mini tokens and USD 0.022/million regional embedding tokens. Quotas
limit request rate, not total spending; application token budgets are still needed.

## Build steps
Expected output is stated *before* you run each step. If you see something else, stop and check the failure table below.

### Step 1 — Add the Azure OpenAI module
One account, two deployments: chat = `gpt-4.1-mini` version `2025-04-14`,
embeddings = `text-embedding-3-small` version `1` (intended default 1,536-dim).
Use East US independently of the existing resources' Central India location.
Chat uses GlobalStandard; embeddings use Standard. Set capacity 10 for 10k TPM
per model, with 10..30 bounds, and verify actual token limits in Azure's response.
Disable API keys and dynamic throttling; use `NoAutoUpgrade` and record lifecycle
dates. Pin returned model versions in the README; measure embedding dimensions
when the client is wired rather than claiming a deployment validates response shape.

**Expected output:** Both deployments listed with state succeeded; versions recorded, not assumed.

### Step 2 — Add AI Search — Free tier
SKU `free`, 1 replica / 1 partition (Free fixes these anyway). Add the SKU as a
parameter whose allowed list is `free`, `basic`. Include the SKU in the service
name: **Free cannot be upgraded to Basic in place**. A later approved change to
`basic` creates a new paid service; rebuild/migrate indexes, switch clients,
verify, then explicitly retire the old Free service. Incremental deployment
does not delete it. See [tier changes](https://learn.microsoft.com/en-us/azure/search/search-sku-tier#tier-changes).
Enable Entra-only data-plane authentication; scoped role assignments arrive on
Day 4. Free supports inbound RBAC but not outbound indexer managed identities.
Keep semantic ranker disabled until its lesson.

**Expected output:** Search service provisioning state succeeded; pricing tier shows Free.

### Step 3 — Redeploy everything
Full `az deployment group create` again — all modules, not just the new ones. Idempotence is a feature you verify, not assume.

**Expected output:** Second full deployment succeeds with no manual fixes; pre-existing resources unchanged.

### Step 4 — 15-minute cost review (standing Friday habit)
Cost Management: actual spend so far, forecast, top resource. Write the number in the README log.

**Expected output:** Record the actual returned spend/currency, forecast, and top
resource when available. An empty cost response is not a verified zero bill;
record unavailable forecasts explicitly and recheck after reporting catches up.
Historical USD estimates are not a current subscription-specific price quote.

## Common failure modes

| Symptom | Cause | Fix |
|---|---|---|
| Model deployment fails: quota/capacity | Regional capacity for that model version | Try the other pinned version or region pair you control — and record which you landed on; fixed when both deployments list as succeeded |
| Search Free creation refused | One Free service per subscription; regional availability/capacity can also constrain creation | Inventory existing services; do not delete or reuse unrelated workloads without approval. Use the supported region and resolve ownership before deploying |
| Chat validation returns `ServiceModelDeprecating` | A catalog-listed model/version no longer permits new deployments | Stop the model step, record the error, and select an approved supported replacement; do not mark the lesson complete from Search alone |
| TPM quota set but loop still expensive | Quota caps rate, not total spend | That's what Day 1's budget alerts are for — two different controls; note the distinction in your log |

## Independent verification (checkpoint)
`az cognitiveservices account deployment list` shows both models AND a fresh full Bicep deployment succeeds end-to-end. Pass requires the second condition — a resource that only exists from a partial deploy is Week 1 debt.

## Unaided probe (closed-guide)
State your confidence (0–100%) before checking each answer.

1. Generative recall: both model names, the embedding dimension, and the two token prices — closed-book.
2. Transfer: a teammate proposes Standard S1 'for headroom.' Using only numbers from this guide, make the one-paragraph case against it.
3. Prediction: which resource hits its Free ceiling first in Week 2, and what exactly happens when it does?

## Definition of done
- [ ] All build steps completed with expected outputs matched
- [ ] Independent verification passed
- [ ] Unaided probe: majority correct *with explanations* (else this day's KCs are `fragile` — repair scheduled, see HOW-WE-LEARN.md)
- [ ] Project left running; checkpoint committed
- [ ] Log entry written (below) and PROGRESS.md updated

## Log entry prompt
Write your own 3 lines — *what I built / what broke and why / what I still can't do unaided* — then set this day's status in PROGRESS.md (`assisted` if any step was demonstrated for you, `mastered` only when the probe passed unaided).

## Preview of tomorrow
Tomorrow is the long block: managed identity + RBAC, then the walking skeleton. Bring coffee; it's the week's integration day.
