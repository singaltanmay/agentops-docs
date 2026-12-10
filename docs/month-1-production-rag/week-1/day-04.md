# Day 4 — Keyless access — managed identity + RBAC

**Week 1 · Long build · 2–3 hrs** · Month 1 — Production RAG

## Current implementation — 2026-11-06

Verified with assistance: one user-assigned app identity, resource-scoped RBAC,
and a local CLI-backed embedding call returning HTTP 200 and 1,536 finite values.
No deployed app has exercised the identity yet; that is Day 5's gate.
Search Free supports inbound Entra authentication but **not outbound managed
identities**; Search-to-Blob/OpenAI access is deferred until an approved
Basic-tier migration. Do not silently upgrade or fall back to keys.
See the [verified role map and commands](../../../README.md#day-4-checkpoint--assisted)
and [Search managed-identity prerequisites](https://learn.microsoft.com/en-us/azure/search/search-how-to-managed-identities).

## Objective
Create the future app's managed identity and scoped OpenAI/Search permissions,
plus developer OpenAI access, without keys in code. Verify a local keyless
embedding call and a source key-pattern scan. Map Search-to-Blob/OpenAI as
deferred because the current Free tier cannot host that outbound identity.

## Why this exists
'No keys in code, ever' is a production pattern and an interview story in one. It also de-risks everything after today: there is no secret to leak from a screenshot, a log, or a public repo.

## Retrieval warm-up (closed-book, 8–12 min)
1. **Yesterday (Day 3):** state its objective and its verification in one sentence each — from memory, guide closed.
2. **3 days ago (Day 1):** one generative item — write the key command, schema, or rule from that day without looking.
3. **Prediction:** predict the output/behaviour of today's first build step before you run it. Write the prediction down.
4. Tag every answer with a confidence (0–100%) *before* checking. Answers + one-line explanations come after all attempts — a miss on a prerequisite for today changes today's plan now, per the opening routine.

## Prerequisite check
Re-run Day 3's independent verification ("Bicep core II — Azure OpenAI + AI Search Free") before starting. If it no longer passes, the environment has rotted — repair it first and compress today's objective; do not stack new work on a broken base.

## Core concept
Every role assignment combines a **principal** (who), **role definition** (what
operations), and **scope** (which resource). For example: the future app identity
gets Search Index Data Reader on this Search service, not Contributor on the
subscription. Management-plane Owner does not automatically grant data-plane
secret reads. Azure CLI login uses the developer identity; a deployed app uses
its own managed identity. Success for one does not prove access for the other.
Implement the map in Bicep rather than creating untracked portal assignments.

## Build steps
Expected output is stated *before* you run each step. If you see something else, stop and check the failure table below.

### Step 1 — Map the assignments on paper first
List caller → callee pairs with status. Today: app → OpenAI (OpenAI User);
app → Search (Search Index Data Reader, query only); developer → OpenAI
(OpenAI User, smoke test); developer → Key Vault (Reader, metadata verification).
Each grant is at the individual resource scope. Deferred: Search → Blob and
Search → OpenAI, pending an approved Basic migration and an actual Search
identity. Choose ingestion write permissions for the actual ingestion caller
later; do not grant the query app index writes or Blob access speculatively.

**Expected output:** A written table with one row per pair. If a row says 'Contributor, subscription' — that's today's misconception to catch before deploying.

### Step 2 — Express the assignments in Bicep
Create a user-assigned app identity, which can be authorized before the Container
App exists and attached in Day 5. Do not provision paid compute just to obtain a
system-assigned principal. Reference its principal ID symbolically from the
role assignments, use deterministic assignment names and explicit principal
types, and redeploy. Pass the signed-in user's object ID as
`developerPrincipalId` for the two local developer grants.

**Expected output:** Deployment succeeds; `az role assignment list` shows your rows and no extras.

### Step 3 — Prove keyless works
Use [the saved smoke script](../../../ingestion/smoke_embeddings.py), pinned
dependencies, and your CLI login:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m unittest discover -s tests -v
AZURE_TOKEN_CREDENTIALS=AzureCliCredential .venv/bin/python \
  -m ingestion.smoke_embeddings \
  --endpoint https://aoai-agentops-dev-n6427cwl3zfzo.openai.azure.com/
```

`DefaultAzureCredential` supplies an Entra bearer-token provider to the OpenAI
client. The explicit local credential selection avoids accidentally testing
another identity. One short request is billable; retries are disabled.

**Expected output:** summary reports HTTP 200 and exactly 1,536 finite vector
values. Do not print or save tokens/vector contents. The saved script becomes
a Week 2 smoke test. This is developer access, not managed-runtime access.

### Step 4 — Prove the negative
Run `rg --files-with-matches -i 'api[-_]key|AccountKey=|SharedAccessSignature=|key[[:space:]]*=' app/ ingestion/ infra/`
and list only Key Vault secret/key metadata to confirm no manually stored keys.
File-name-only search avoids printing a credential if one is accidentally found.

**Expected output:** zero matching source files (ripgrep exit 1), plus zero vault
secret/key entries. Exit 2 is a scan error, not a pass. This targeted pattern
check is not a complete secret audit; repeat it at the Week 1 gate.

## Common failure modes

| Symptom | Cause | Fix |
|---|---|---|
| Keyless call returns 401/403 | RBAC propagation delay (minutes is normal) or wrong data-plane role | Wait, re-check the role is a *data* role at the right scope; fixed when the same script succeeds untouched |
| Works locally, conceptually murky | Procedural mimicry risk — gate holds the KC | Do the teach-back probe below before advancing; KC-03 stays *fragile* until Day 7's redeploy |
| Role assignment Bicep fails on principal ID | Identity created in the same deployment, ordering | Reference the identity resource symbolically so Bicep orders it; fixed when a single deployment creates both |

## Independent verification (checkpoint)
The embeddings script runs keyless (200 + 1,536-dim vector) AND the repo grep finds zero keys. Both are binary; there is no partial pass.

## Unaided probe (closed-guide)
State your confidence (0–100%) before checking each answer.

1. Teach-back: explain principal / role / scope using one of today's real assignments, and name the alternative you rejected (keys in Key Vault) with its actual downside.
2. Debugging (planted): an assignment grants Search the Owner role at subscription scope and everything 'works.' Find what's wrong and state the fix — functionality is not evidence of correctness here.
3. Prediction: tomorrow the container gets a 403 from AOAI while your local script works. Give the two most likely causes, in order.

## Definition of done
- [ ] All build steps completed with expected outputs matched
- [ ] Independent verification passed
- [ ] Unaided probe: majority correct *with explanations* (else this day's KCs are `fragile` — repair scheduled, see HOW-WE-LEARN.md)
- [ ] Project left running; checkpoint committed
- [ ] Log entry written (below) and PROGRESS.md updated

## Log entry prompt
Write your own 3 lines — *what I built / what broke and why / what I still can't do unaided* — then set this day's status in PROGRESS.md (`assisted` if any step was demonstrated for you, `mastered` only when the probe passed unaided).

## Preview of tomorrow
Tomorrow: rest + Week 1 gate in the morning if you want it, or the skeleton today-adjacent — the plan puts the walking skeleton on Day 5 (Sun) as the long block if Saturday ran long. Either way: next build is the FastAPI skeleton.
