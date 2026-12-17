# AgentOps Workbench

Cumulative implementation for the AgentOps production RAG and agentic systems course.

## Workflow

Keep course documentation and implementation in this repository. Use branches
for lesson work rather than creating separate repositories or project directories.
Week 1, including Day 1, uses `month1_week1`, tracking `origin/month1_week1`.
Run project commands from this repository's root.

Start with the [course guide](docs/README.md), follow
[Day 1](docs/month-1-production-rag/week-1/day-01.md), and record evidence in
[the progress tracker](docs/PROGRESS.md).

## Repository layout

- `docs/`: course lessons, resources, and progress evidence.
- `app/`: application API and UI.
- `infra/`: Bicep infrastructure and deployment configuration.
- `ingestion/`: corpus preparation and indexing.
- `evals/`: evaluation datasets and runners.
- `data/`: project data; never store credentials or private datasets here.

## Days 14–20 implementation

The cited-answer product is implemented as an experimental, explicitly configured
baseline. Do not infer completion of live lesson gates from passing mocked tests.
The [progress tracker](docs/PROGRESS.md) records verified results and pending gates.

- [`app/rag.py`](app/rag.py): query embedding, Azure AI Search retrieval, strict
  structured generation with `gpt-4.1-mini`, an evidence-bound enum of citation IDs,
  and complete section paths attached deterministically from the retrieved evidence.
- [`app/main.py`](app/main.py): authenticated `POST /ask`, `GET /chunks?chunk_id=...`,
  and `POST /feedback`; existing `/complete` and exact `/health` remain.
- [`app/ui/`](app/ui/README.md): Next.js/TypeScript UI, MSAL/PKCE login, citation
  expansion through the API, and explicit correctness feedback.
- [`infra/rag-queries.kql`](infra/rag-queries.kql): stage latency, refusal rate,
  citation counts, and correlation queries. No question/answer contents or tokens
  are intentionally logged. Azure semantic reranking is timed inside retrieval,
  not falsely reported as a separately measurable call.
- [Delivery workflow](.github/workflows/delivery.yml): tests and UI build on PRs;
  gated OIDC login, SHA-tagged ACR builds, app updates, and an authenticated
  5-call citation/refusal smoke gate on `main`. Infrastructure stays manual.

### Run the RAG API locally

Use the existing virtual environment, or install the declared requirements first.
All six retrieval settings are required together: partial configuration fails startup,
and absent configuration leaves `/ask` and `/chunks` explicitly unavailable (503).
`hybrid`, top-k 5 is a **provisional integration baseline**, not a measured final winner.

```bash
export AZURE_TOKEN_CREDENTIALS=AzureCliCredential
export AZURE_OPENAI_ENDPOINT=https://aoai-agentops-dev-n6427cwl3zfzo.openai.azure.com/
export AZURE_OPENAI_CHAT_DEPLOYMENT=gpt-4.1-mini
export AZURE_OPENAI_EMBEDDING_DEPLOYMENT=text-embedding-3-small
export AZURE_SEARCH_ENDPOINT=https://srch-agentops-dev-basic-n6427cwl3zfzo.search.windows.net
export AZURE_SEARCH_INDEX=agentops-day14-small-20261217
export RAG_MODE=hybrid RAG_TOP_K=5 RAG_VECTOR_DIMENSIONS=1536
export FEEDBACK_JSONL_PATH=/tmp/agentops-feedback.jsonl
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In explicit local CLI mode only, feedback can append to the configured JSONL path.
In Azure, use `FEEDBACK_STORAGE_ENDPOINT=https://<account>.blob.core.windows.net`.
Each feedback record becomes a separate, create-only `.jsonl` Blob in the private
`feedback` container, avoiding concurrent append races. Questions, answers and labels
are intentionally persisted there, not in telemetry; restrict access accordingly.
The API identity has Blob Data Contributor only on that container, not the corpus.

`/ask` returns `{answer, citations: [{chunk_id, section_path}], answerable}`.
Supported answers require nonempty, deduplicated citations; refusals require no
citations. The model selects citation IDs, not source metadata: the server rejects
unknown IDs and attaches the original, complete section-path arrays. Model refusals,
truncation, invalid schema, and invented citations are errors, never success-shaped
substitutes. No retrieval results is a
valid insufficient-evidence refusal. Citation resolution proves existence, not
faithfulness or factual correctness. No cross-mode raw-score cutoff is guessed.

Limits: one inference/feedback operation at a time per process, 2,000-character
question, top-k 1–10, 24,000-character serialized chunk-context budget, 700 maximum
answer-output tokens, 30-second upstream timeout, no automatic inference retries.
Answer-quality scoring and the final mode/top-k decision remain separate gates.
The dated OpenAI API is `2024-10-21` for structured-output support.

### Verification

```bash
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m pip check
npm ci --prefix app/ui
NEXT_TELEMETRY_DISABLED=1 npm run build --prefix app/ui
az bicep build --file infra/main.bicep --stdout > /dev/null
az bicep build --file infra/delivery-identity.bicep --stdout > /dev/null
```

For the live 15-call checkpoint, keep API caller auth enabled and use
[`evals/smoke_rag_api.py`](evals/smoke_rag_api.py) with `--azure-cli --api-client-id
<api-client-id> --url <https-api-origin> --report <report.json>`. Tokens stay in
process memory, not shell arguments or output. The check requires 10 supported
answers, schema validation and citation resolution on every result, and at least
4/5 correct refusals. The CI subset uses `--count 5` and requires both refusals.
These are not human correctness scores. The separate, explicit
[`ask-smoke-v1.jsonl`](evals/ask-smoke-v1.jsonl) checks concrete, in-scope concepts
rather than reusing ambiguous section-summary prompts from the retrieval probe.
The CLI spaces requests 65 seconds apart at the current 10k-TPM deployment quota;
this avoids mistaking an intentionally exceeded quota for an application regression.

### Hosting and delivery setup

Cloud actions require the approved subscription/resource scope and cost approval.
`infra/main.bicep` adds opt-in `uiImageDigest`/`uiAuthClientId` and explicit
`ragIndexName`/`ragMode`/`ragTopK` settings. UI hosting uses the existing Consumption
environment, 0.25 vCPU/0.5 GiB, min 0/max 1 replica, and a distinct image-pull-only
identity. API caller authentication must remain enabled for public ingress.
Configure the SPA's exact HTTPS `/auth` redirect and delegated `access_as_user`
permission; no client secret or wildcard redirect is needed.

The [delivery identity template](infra/delivery-identity.bicep) creates an OIDC trust
for `repo:singaltanmay/agentops-docs:environment:production`. Its ACR Tasks Contributor
grant is registry-scoped; Container Apps Contributor grants are scoped to the two
apps. There is no subscription-wide Contributor or role-assignment permission.
Separately expose the API application role `SmokeTest.Run` for Applications and
assign it to the CI service principal. Set both `API_AUTH_SMOKE_CLIENT_ID` and
`API_AUTH_SMOKE_PRINCIPAL_ID` on the API. The JWT guard requires exact tenant,
audience, issuer, client and principal IDs and the role; machine access is limited
to `/ask` and `/chunks`, never `/complete` or feedback.

Federation is opt-in (`enableFederation=false` by default). Configure GitHub's
`production` environment to allow only `main` and require a reviewer **before**
deploying the identity template with `enableFederation=true`. Leaving the trust
disabled until that protection exists prevents an environment-only OIDC subject
from implicitly trusting other branches. Set these **non-secret** environment variables:
`AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`,
`AZURE_RESOURCE_GROUP`, `AZURE_CONTAINER_REGISTRY`, `AZURE_API_APP`,
`AZURE_UI_APP`, `AZURE_API_URL`, and `API_AUTH_CLIENT_ID`.
OIDC does not require an Azure client secret. A merged-PR production change and
a deliberately red smoke run are still required to prove Day 20; a workflow file
or local lint pass alone does not.

Verified public Central India rates on 2026-12-17: active Consumption CPU
USD 0.000024/vCPU-second and memory USD 0.000003/GiB-second. A continuously active
0.25-vCPU/0.5-GiB UI is about USD 20.09 per 31 days before shared allowances,
excluding requests, logs, transfer, storage and tax. Scale-to-zero is not a spending
cap. ACR task processing has a USD 0.0001/vCPU-second billable tier after applicable
allowances. The UI shares the existing environment; no paid Dedicated/GPU profile
is introduced. Sources: [Container Apps retail meters](https://prices.azure.com/api/retail/prices?$filter=serviceName%20eq%20%27Azure%20Container%20Apps%27%20and%20armRegionName%20eq%20%27centralindia%27),
[ACR retail meters](https://prices.azure.com/api/retail/prices?$filter=serviceName%20eq%20%27Container%20Registry%27%20and%20armRegionName%20eq%20%27centralindia%27).

### Scoped cleanup (review before running)

These are cleanup instructions, not commands run automatically. Preserve the existing
API, corpus, feedback and old indexes. Removing an identity does not necessarily
remove its role assignments: remove the new principal's scoped assignments first.

```bash
# Remove only the new UI preview, after confirming it is no longer needed.
az containerapp delete --resource-group rg-agentops-dev \
  --name ca-agentops-ui-dev-n6427cwl3zfzo --yes
# After removing their scoped RBAC and API app-role assignments:
az identity delete --resource-group rg-agentops-dev --name id-ca-agentops-ui-dev-n6427cwl3zfzo
az identity delete --resource-group rg-agentops-dev --name id-agentops-github-delivery
```

If rejecting the retrieval experiment, delete only Search index
`agentops-day14-small-20261217` using the Search data-plane DELETE API after approval.
Disable semantic ranking if unused; never switch to Standard billing implicitly.

## Azure configuration (historical foundation)

- Subscription: Visual Studio Enterprise Subscription; selected, enabled, and
  Azure CLI sign-in verified on 2026-11-03.
- Offer: MSDN, `MS-AZR-0063P`; billing currency: INR.
- Portal credit snapshot (2026-11-03): starting credit displayed as INR 12.50K
  (rounded); remaining credit: INR 12,479.94.
- Current billing period: 2026-10-10 through 2026-11-09. The next cycle is
  expected to start on 2026-11-10; an explicit credit reset timestamp was not shown.
- Spending limit: enabled; the portal offered to remove it, and it was left unchanged.
- Project resource group: `rg-agentops-dev`, Central India metadata location.
- Monthly resource-group budget: `agentops-monthly-inr`, INR 10,000, calendar
  monthly, 2026-11-01 through 2027-10-31.
- Alerts: six enabled notifications (actual and forecast at 50%, 80%, and 100%)
  to the signed-in Azure account.
- Existing resources in other resource groups were observed and left untouched.

Budget alerts are notifications, not a hard spending cap. This budget is scoped
to the project resource group and uses calendar months, while subscription
billing runs from the 10th to the 9th. Subscription-wide credit usage can include
resources outside the project group. Keep headroom and monitor the subscription
balance.

## Resources

| Resource | SKU cap | Monthly cost |
|---|---|---|
| Blob Storage `stn6427cwl3zfzo`, private `corpus` container | StorageV2, Hot, Standard_LRS only | Empty: approximately INR 0; first storage tier approximately INR 1.90/GB-month, plus operations and transfer |
| Key Vault `kv-n6427cwl3zfzo` | Standard only, RBAC authorization | Empty/unused: approximately INR 0; standard operations approximately INR 2.86/10,000 |
| Log Analytics `log-agentops-dev-n6427cwl3zfzo` | PerGB2018 only, 31-day retention, 1 GB/day ingestion cap | No ingestion: approximately INR 0; approximately INR 306.64 per billable GB ingested |
| Application Insights `appi-agentops-dev-n6427cwl3zfzo` | Workspace-based `web` component; no separate SKU | Logs billed through the linked workspace; do not count ingestion twice |
| AI Search `srch-agentops-dev-basic-n6427cwl3zfzo` (active) + `srch-agentops-dev-free-n6427cwl3zfzo` (legacy) | Basic + Free, each one replica / one partition, semantic ranker disabled | Basic is billable (dominant fixed cost); Free remains non-billable while migration evidence is retained |
| Azure OpenAI `aoai-agentops-dev-n6427cwl3zfzo` | S0; GPT-4.1 mini Global Standard and embeddings Standard, each 10k TPM | Usage-based; chat USD 0.40 input / 1.60 output per million tokens; embeddings USD 0.022/million tokens |
| Application identity `id-agentops-dev-n6427cwl3zfzo` | User-assigned managed identity; resource-scoped data roles only | No additional managed-identity charge; downstream service calls remain billable |
| Container registry `acrn6427cwl3zfzo` | Basic only; admin and anonymous pull disabled | INR 15.8651/day; approximately INR 491.82 for 31 days, plus builds and applicable overages |
| Container Apps environment `cae-agentops-dev-n6427cwl3zfzo` | Consumption workload profile only | No Dedicated profile management fee; app compute and logs billed separately |
| API `ca-agentops-dev-n6427cwl3zfzo` | Consumption, 0.25 vCPU / 0.5 GiB, min 0 / max 1 replica | Active usage and requests, subject to shared free allowances; not guaranteed free |

The storage, vault, monitoring, and Search rows use illustrative Central India public retail rates in INR;
the OpenAI row uses East US public retail rates in USD. Rates were
queried on 2026-11-06 from the [Azure Retail Prices API](https://prices.azure.com/api/retail/prices).
They are not a subscription-specific quote or guaranteed monthly maximum.
Allowances, subscription-wide usage, taxes, operations, transfer, and other meters
can change the bill. No corpus is loaded; Day 5 introduces app/platform telemetry.
At 31 billable GB/month, ingestion alone would be approximately INR 9,505.73
before allowances and tax, almost the entire project budget.

The [daily cap](https://learn.microsoft.com/en-us/azure/azure-monitor/logs/daily-cap)
is an emergency safeguard: it can overshoot, and reaching it stops covered log
collection until the workspace resets. It is not a hard financial cap. Control
telemetry volume and add application-side sampling when telemetry is wired.

## Day 5 checkpoint — assisted

Day 6 local corpus preparation is now available in the
[corpus card](data/README.md) and [manifest](data/corpus-manifest.json).
The pinned Kubernetes release-1.36 snapshot contains 396 scoped Markdown
files (3,867,084 bytes). Day 6 was completed with assistance on 2026-12-09:
the resumed live API smoke and container-scoped CLI Blob access passed, and
all 396 blobs were uploaded and independently downloaded with matching paths,
sizes, SHA-256 hashes, and source metadata. The
[verification receipt](data/corpus-blob-receipt.json) retains Blob ETags.
This is raw document storage, not an ingested Search index or connected RAG.

Verified on 2026-11-07 with agent assistance: the walking skeleton is deployed
and returns real completions over public HTTPS, with caller authentication,
server managed identity and actual Application Insights ingestion.
Dynamic source networks are allowed **only with the deployed Entra JWT gate**;
the API restricts generation to the configured signed-in user and API scope.
Health is public. This is the explicitly documented authenticated alternative
to the original anonymous-caller checkpoint, not anonymous model access.
No unaided assessment or mastery is claimed.
The [API](app/main.py) has `GET /health` returning exactly `{"status":"ok"}` and
`POST /complete` accepting `{"prompt":"What is a Kubernetes pod?"}`. It returns
text, actual model, finish reason, token usage, and model-call latency in
milliseconds. This is a plain model completion, **not retrieval/RAG**.

Run locally from the repository root:

```bash
.venv/bin/python -m pip install -r requirements.txt
export AZURE_OPENAI_ENDPOINT=https://aoai-agentops-dev-n6427cwl3zfzo.openai.azure.com/
export AZURE_OPENAI_CHAT_DEPLOYMENT=gpt-4.1-mini
export AZURE_TOKEN_CREDENTIALS=AzureCliCredential
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In another terminal:

```bash
curl --fail-with-body http://127.0.0.1:8000/health
curl --fail-with-body http://127.0.0.1:8000/complete \
  -H 'Content-Type: application/json' \
  -d '{"prompt":"In one sentence, what is a Kubernetes pod?"}'
.venv/bin/python -m unittest discover -s tests -v
```

Configuration fails explicitly without an account endpoint and selected credential.
Local execution uses only Azure CLI credentials. Azure execution must set
`AZURE_TOKEN_CREDENTIALS=ManagedIdentityCredential` and `AZURE_CLIENT_ID` to the
attached Day 4 user-assigned identity. No credentials are embedded in the
[Dockerfile](Dockerfile); [.dockerignore](.dockerignore) restricts uploaded source
to the app and build inputs, excluding Git history, local environments, and tests.
The image uses a non-root user and port 8000. Local Docker daemon access is
denied; ACR cloud builds and the initial deployed image's runtime are verified.

Controls: one generation at a time per process, 2,000-character trimmed input,
128 maximum output tokens, 30-second SDK timeout, and no SDK retries. Callers
cannot override the deployment, system prompt, or token limit. Busy requests
return 429; validation and upstream failures return explicit non-success statuses.
These limits are **not a spending cap or caller authentication**. `/health`
checks process liveness, not model availability. The deployed image enforces caller JWT authentication. Do not remove the
guard while dynamic-network ingress is enabled.

Verified on 2026-11-06: 31 tests and `pip check` passed, including compiled Bicep
controls and in-memory trace privacy/export checks. Two initial actual local
HTTP completions used `gpt-4.1-mini-2025-04-14`, each 57 input / 32 output tokens,
89 total, zero cached tokens. Measured curl wall times: 2,667 ms then 741 ms;
application model-call times: 2,601 ms then 723 ms. These are local first/second
requests, not cloud cold/warm measurements. The temporary server was stopped.
A further live HTTP smoke after tracing changes returned 57 input / 31 output
tokens, 88 total, cached 0, and 2,082 ms model-call time; that server was also
stopped. Subsequent cloud evidence is recorded below.

### Cloud evidence and resolved blockers

Verified on 2026-11-06/07:

- Hosting deployments `day05-hosting` and `day05-app` succeeded; ACR build `cu1`
  produced the deployed image digest
  `sha256:2da17daca406e412dccab622ea9c02c8d61191e9d2a811c5a41b1907877237e5`.
  Registry image pulls use the attached identity, not a registry password.
- A client with a cleared environment inside the deployed container called
  `/complete` over loopback HTTP. The app returned
  `gpt-4.1-mini-2025-04-14`, 57 input / 33 output tokens (90 total), and
  2,818 ms model-call time. Its response was successful; the controller's
  assertion failed because the console prefixed its result with a shell prompt.
  No repeat inference was used to conceal that harness failure.
- An actual `AppRequests` row at `2026-11-07T00:15:43.748579Z` independently
  recorded HTTP 200, success, and the same model/token/latency values. This
  proves managed-identity inference and authenticated telemetry ingestion,
  **not external HTTPS access**.
- Read-back confirmed four resource-scoped app grants and six project
  descendant role assignments, with Search Free, pinned model versions,
  capacities, and disabled OpenAI/Application Insights local authentication
  preserved.
- Initial external HTTPS returned plain `403 RBAC: access denied`. IP-echo services
  returned changing addresses from both this environment and an isolated ACR
  task; no unrestricted ingress rule was added. Task `cu2` failed on multiline
  command transport; structured task `cu3` pulled the image but failed its
  stable-IP precondition before calling the API. Neither is successful API
  verification.
- HTTP ingress diagnostics were enabled by `day05-ingress-logs`, but yielded
  no request rows during bounded checks. Resource-specific tables are
  `ContainerAppHTTPLogs`, `ContainerAppConsoleLogs`, `ContainerAppSystemLogs`,
  and `AppRequests`, without `_CL`. HTTP logs can include paths/query strings
  and forwarded IPs: never put credentials in URLs.
- During the initial restricted-network investigation, min replicas was temporarily raised for the authorized console test, then
  restored to **0**; max remains **1**, CPU 0.25, memory 0.5 GiB, and the single
  /32 restriction remains. Observing zero replicas before a rejected HTTPS
  request did not establish a successful cold-start measurement. Subsequent
  authenticated public verification is recorded below.

### Caller authentication — deployed and verified

The [JWT guard](app/auth.py) separates **caller-to-API authorization** from
**API-to-OpenAI managed identity**. With all three `API_AUTH_CLIENT_ID`,
`API_AUTH_TENANT_ID`, and `API_AUTH_ALLOWED_USER_ID` settings absent, legacy
network-restricted mode remains. Partial, empty, or invalid UUID settings fail
startup rather than silently disabling authentication.

Enabled mode requires an RS256-signed Entra v2 token with the exact tenant
issuer, API client-ID audience, valid lifetime, configured user object ID,
and delegated `access_as_user` scope. Missing/invalid tokens return 401;
unauthorized users/scopes return 403; signing-key connectivity failures return
503. These paths make no model calls. Health remains public at the application
layer, subject to ingress restrictions. The caller token is never forwarded to
OpenAI.

A credential-free, single-tenant registration
`AgentOps-Workbench-API-dev-n6427cwl3zfzo` and its service principal now exist.
API client ID: `99d62df4-8d69-4984-8dcb-0f05d3b539c7`; scope:
`api://99d62df4-8d69-4984-8dcb-0f05d3b539c7/access_as_user`.
It requests v2 access tokens and preauthorizes Azure CLI for that scope.
No client secret, certificate, or additional Azure RBAC grant was created.
Initial token acquisition returned **AADSTS65001** and attempted interactive
sign-in/consent. Browser launch was unavailable; that waiting process was
stopped. A later normal Azure CLI token-acquisition retry succeeded without an
interactive prompt or any consent-grant operation. The exact reason the initial
failure resolved is not established; no consent bypass or programmatic grant
was used. The real token passed signature, issuer, audience, tenant, user,
scope and lifetime validation, then authorized actual deployed inference.

On 2026-11-07 all **37 tests** and dependency consistency checks passed,
including real RSA signatures, rejected claims/lifetimes, no-model-call
rejections, legacy behavior, and compiled-template auth/ingress gates.
ACR build `cu4` succeeded with tag `agentops-api:day05-20261107-v2`, digest
`sha256:1d394716d9999ae9fa2a3625b969394db0129018a25a13109a8eb130e8e1e9c8`.
Deployment `day05-caller-auth` installed this image/config while retaining
/32. Live console HTTP checks verified health 200, missing/malformed caller
tokens 401 with Bearer challenges, and an authorized completion:
57 input / 32 output tokens, 89 total, cached 0, model-call latency 2,939 ms.
An earlier positive console harness failed to obtain a result; corrected
terminal framing and echo-disabled token input produced the verified result.
Tokens were held in memory and sent over stdin, never stored in source,
files, environment variables, or CLI arguments, and console content was
withheld on failure to avoid credential disclosure.

Only after verifying the deployed gate did `day05-authenticated-ingress`
explicitly enable `allowDynamicClientIngress=true`. Final read-back verified
the exact JWT image/config, configured user, managed-identity runtime and image
pull, HTTPS, min 0/max 1, 0.25 vCPU/0.5 GiB, four app roles and six project
descendant grants. Search remains Free, both models retain their pinned
versions/capacity 10/NoAutoUpgrade, and OpenAI/Application Insights local
authentication remains disabled. The project still has ten top-level resources.

### Public authenticated cold/warm evidence

Observed **zero replicas** for revision
`ca-agentops-dev-n6427cwl3zfzo--0000011` at
`2026-11-07T00:49:12.139845Z`, then invoked completion before health:

| External check | HTTP | HTTPS wall time | Model-call time | Input / output / total tokens |
|---|---|---|---|---|
| First request after observed zero replicas | 200 | 24,388 ms | 2,871 ms | 57 / 32 / 89 |
| Immediate warm repeat | 200 | 1,563 ms | 901 ms | 57 / 32 / 89 |
| Health after completions | 200 | Not benchmarked | No model call | None |
| Missing caller token | 401, Bearer challenge | Not benchmarked | Rejected before inference | None |
| Malformed caller token | 401, Bearer challenge | Not benchmarked | Rejected before inference | None |

Both completions returned nonempty `gpt-4.1-mini-2025-04-14` answers,
`finish_reason: stop`, and zero cached tokens. This does not demonstrate a
prompt-cache discount. The two public model calls total USD 0.000148 at public
token rates, not an invoice; hosting, builds, logs and other meters are separate.
Model-call latency excludes startup/network overhead, so it is not the user's
full request latency.

Actual `AppRequests` rows independently match the public calls:

| TimeGenerated (UTC) | Result | Request duration | Model-call time | Input / output tokens |
|---|---|---|---|---|
| 2026-11-07T00:49:33.449002Z | 200, success | 3,033 ms | 2,871 ms | 57 / 32 |
| 2026-11-07T00:49:37.142101Z | 200, success | 903 ms | 901 ms | 57 / 32 |
| 2026-11-07T00:49:39.464731Z | 401 | 1 ms | Absent | Absent |
| 2026-11-07T00:49:40.118873Z | 401 | 1 ms | Absent | Absent |

The [independent smoke client](evals/smoke_deployed_api.py) uses only the
standard library, clears its environment, and receives only an API-scoped token
on stdin, not an OpenAI token or Azure SDK credential. Its authenticated mode
skips the failed IP-echo coordination and checks both completions, exact health,
and unauthorized rejections. All **41 tests** now pass, including four smoke
client tests; dependency consistency and Bicep controls pass.

To rerun the authenticated smoke without printing or persisting a token:

```bash
.venv/bin/python - <<'PY'
import json
import subprocess
import sys

token = json.loads(subprocess.check_output([
    "az", "account", "get-access-token",
    "--scope", "api://99d62df4-8d69-4984-8dcb-0f05d3b539c7/access_as_user",
    "-o", "json",
], text=True))["accessToken"]
subprocess.run([
    sys.executable, "evals/smoke_deployed_api.py",
    "--url", "https://ca-agentops-dev-n6427cwl3zfzo.kindsand-4af2cd79.centralindia.azurecontainerapps.io",
    "--bearer-stdin", "--wait-seconds", "0",
], input=token + "\n", text=True, env={}, check=True)
PY
```

An ordinary rerun is not automatically a cold measurement: observe zero replicas
through management-plane inspection first, without pre-warming health.
Day 5 is technically complete **with assistance under the authenticated
adjustment**. No anonymous external success, unaided mastery, commit or push is
claimed. Min replicas remains 0; the registry continues to incur charges.

Tracing uses FastAPI 0.162.0's native request spans and a pinned Azure Monitor
exporter (1.0.0b59, a prerelease package). If
`APPLICATIONINSIGHTS_CONNECTION_STRING` is absent, export is deliberately off;
an explicitly empty value is rejected. When configured, the exporter receives
the same Entra credential as model inference, with no offline telemetry files.
Request traces include token counts, model names, HTTP status, and model-call
latency. Prompt/answer bodies and authorization headers are not captured in the
tested configuration; validation logging and operation-level spans are disabled.
Health probes are excluded from request tracing; console/platform logs are
separate and may still include probe access logs. Export queues are
drained on shutdown before closing the credential.

### Hosting cost review

Central India public INR retail meters queried on 2026-11-06:

| Proposed resource/use | Estimate before allowances and tax |
|---|---|
| ACR Basic, no admin credentials | INR 15.8651/day; INR 491.82 for 31 days |
| Example ACR build: 2 vCPU for 5 minutes | INR 5.70 at INR 0.0095/vCPU-second; actual duration varies |
| Container Apps Consumption, 0.25 vCPU / 0.5 GiB, min 0 / max 1 replica | INR 1.305 for 30 active minutes; INR 1,941.84 if active continuously for 31 days |

Container Apps active rates: INR 0.0023/vCPU-second and
INR 0.0003/GiB-second; requests INR 38.0915/million before the free grant.
[Monthly subscription-wide grants](https://learn.microsoft.com/en-us/azure/container-apps/billing)
are 180,000 vCPU-seconds, 360,000 GiB-seconds, and two million requests. Remaining
allowances have **not** been verified. Scaled-to-zero app compute is not billed;
registry charges continue. Avoid Dedicated profiles, private endpoints, and other
paid environment features for this build.

Model calls, telemetry into the existing capped workspace, transfer, storage
overages, and taxes are additional. Three measured local completion calls total
171 input / 95 output tokens, USD 0.0002204 at public token rates, not a
reconciled invoice.
Sources: [Azure Retail Prices API](https://prices.azure.com/api/retail/prices)
and [Container Apps billing](https://learn.microsoft.com/en-us/azure/container-apps/billing).
No monthly maximum or guaranteed zero-cost hosting is claimed.

Proposed public HTTPS ingress is IPv4-allowlisted rather than unrestricted.
Runtime also needs registry-scoped `AcrPull` and Application-Insights-scoped
`Monitoring Metrics Publisher` grants. Initial approval forms could not obtain a user decision, so implementation first
remained local-only. After the reviewed scope and costs were presented, repeated
explicit follow-up instructions to finish the remaining deployment were treated
as authorization for that specific scope, not upgrades or unrelated resources.
Hosting bootstrap and application deployment have now succeeded; the existing
Day 4 resources remain.

### Deployment source and cleanup

[The hosting module](infra/modules/hosting.bicep) is wired into the cumulative
template behind `deployHosting=false`. Enabling it requires an explicitly
approved IPv4 address (`allowedIngressIpv4`, without a CIDR suffix). Default
ingress appends `/32`. Only the explicit combination of
`allowDynamicClientIngress=true` and a nonempty `apiAuthClientId` removes source
restrictions; the template cannot inspect an image to prove its JWT guard.
Never enable that combination with the original deployed image.
Basic registry credentials and anonymous pulls are disabled. The environment
has only a Consumption workload profile, and console/system/HTTP diagnostics target
the existing workspace without reading workspace keys.

Two stages are necessary: bootstrap creates the registry/environment and scoped
grants, then ACR builds the image. A second deployment sets `appImageDigest` to
the returned `sha256:...` value and creates the app from that immutable digest,
not a mutable image tag. App ingress/probes target port 8000, scaling is 0..1,
and identity selection is managed-identity-only. Its scoped `AcrPull` grant
permits image downloads; `Monitoring Metrics Publisher` permits authenticated
Application Insights telemetry, not administration.

Both default and hosting-bootstrap Azure **validation** passed without a
deployment. The bootstrap check used documentation-only IP `203.0.113.1`;
that is not the approved source address and must not be used for deployment.
Subsequent deployment proved image build/pull, runtime identity, JWT enforcement,
authenticated public HTTPS and real telemetry export as described above; the
group now has ten top-level project resources. No registry admin password or
model key was needed. Validation alone did not establish these runtime results.

**Cleanup plan, only when teardown is explicitly requested:** stop/delete
the new app first, delete its environment and Basic registry, and remove the
new telemetry grant on the existing Application Insights resource. Capture that
assignment's exact resource ID from the hosting-enabled deployment output
`telemetryRoleAssignmentId` before cleanup:

```bash
az containerapp delete -g rg-agentops-dev -n ca-agentops-dev-n6427cwl3zfzo --yes
az containerapp env delete -g rg-agentops-dev -n cae-agentops-dev-n6427cwl3zfzo --yes
az acr delete -g rg-agentops-dev -n acrn6427cwl3zfzo --yes
# TELEMETRY_ROLE_ASSIGNMENT_ID must be the captured Day 5 assignment, not a role definition ID.
az role assignment delete --ids "$TELEMETRY_ROLE_ASSIGNMENT_ID"
```

Deleting the registry also removes its scoped pull grant. Do not delete the
resource group or the shared Day 4 identity. Setting `deployHosting=false` or
clearing the image digest is **not cleanup**: incremental deployments do not
delete already-created resources or grants, and registry charges would continue.

If explicitly retiring the optional API registration too, first verify its
application/service-principal IDs match the API client ID above. Delete only
that service principal and application, not the shared managed identity:

```bash
az ad sp show --id 99d62df4-8d69-4984-8dcb-0f05d3b539c7 --query '{id:id,appId:appId}' -o json
az ad app show --id 99d62df4-8d69-4984-8dcb-0f05d3b539c7 --query '{id:id,appId:appId}' -o json
# Only after explicit teardown authorization and matching read-back:
az ad sp delete --id 99d62df4-8d69-4984-8dcb-0f05d3b539c7
az ad app delete --id 95bc8b6f-3bdd-44e5-a49c-1606040278a9
```

These cleanup commands have not been executed. No new commit or push was made.

## Day 4 checkpoint — assisted

Verified on 2026-11-06 with agent assistance, without unaided assessment.
At the Day 4 checkpoint, the application identity and scoped grants were ready
and local developer embeddings worked without keys; no Container App existed
yet. The later Day 5 evidence above now proves deployed managed-identity inference.

An assignment has three parts: **principal** (who), **role** (what operations),
and **scope** (which resource). Azure read-back verified exactly these four
resource-scoped assignments, with no extras in the project group:

| Principal | Role | Scope / purpose |
|---|---|---|
| Application user-assigned identity | Cognitive Services OpenAI User | This OpenAI account; model inference |
| Application user-assigned identity | Search Index Data Reader | This Search service; query-only access, not index writes |
| Signed-in developer user | Cognitive Services OpenAI User | This OpenAI account; local smoke test |
| Signed-in developer user | Key Vault Reader | This vault; metadata inspection, not secret-value access |

No subscription/RG Owner or Contributor role was assigned to the app. The
developer's pre-existing subscription roles were left untouched. Vault metadata
initially returned 403 even for the subscription Owner: management-plane
administration is distinct from data-plane access. The scoped Reader grant
allowed verification of **zero secrets and zero keys**, without retrieving values.

**Free-tier adjustment:** Search Free supports inbound Entra/RBAC authentication,
but outbound managed identities require Basic or higher. Search-to-Blob and
Search-to-OpenAI grants are deferred; no unsupported Search identity, paid tier,
keys, or dummy secrets were introduced. The application identity has no Blob
grant yet. Plan ingestion permissions for its actual caller in the corpus lesson.
See [Search managed-identity prerequisites](https://learn.microsoft.com/en-us/azure/search/search-how-to-managed-identities).

A user-assigned identity is deliberate: it can be created and authorized before
the app exists, then attached in Day 5. Its lifecycle is separate from the app.
Deployment outputs expose `appIdentityResourceId`, `appIdentityClientId`, and
`appIdentityPrincipalId`; these are identifiers, not credentials.

### Reproduce access and the keyless smoke test

The optional `developerPrincipalId` is a **user object ID**, not a client ID.
Pass the signed-in user for developer grants; omitting it skips those two grants
on a fresh deployment. Incremental deployment with an empty value does not revoke
previous grants. Runtime identity grants are always included.

```bash
developer_id=$(az ad signed-in-user show --query id -o tsv)
az deployment group create -g rg-agentops-dev -n day04-access \
  --template-file infra/main.bicep \
  --parameters developerPrincipalId="$developer_id"

python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m unittest discover -s tests -v
AZURE_TOKEN_CREDENTIALS=AzureCliCredential .venv/bin/python \
  -m ingestion.smoke_embeddings \
  --endpoint https://aoai-agentops-dev-n6427cwl3zfzo.openai.azure.com/
```

The [smoke script](ingestion/smoke_embeddings.py) uses `DefaultAzureCredential`
and an Entra token provider. The environment selection explicitly restricts the
local credential to Azure CLI; no token is printed or saved. It makes one short
request with automatic retries disabled and prints only status, model,
dimensions, and token usage. Live result: **HTTP 200, model
`text-embedding-3-small`, 1,536 finite values, 6 prompt tokens**. This request is
billable at the embedding rate; it is not a recurring load test.

`day04-access` and `day04-access-repeat` both succeeded. Dependency versions
are pinned in [requirements.txt](requirements.txt). Nine unit tests passed,
and `pip check` found no broken dependencies. Tests reject wrong dimensions,
nonfinite vectors, unexpected response counts/indexes/status, unsafe endpoints,
and report authentication/verification failures explicitly.
What-if still marks the two app assignments `Unsupported` because it cannot
resolve runtime principal expressions, even after deployment; developer grants
show `NoChange` with `NoEffect` principal-type metadata. Exact live role inventory
and repeated deployment verify the assignments, not a claim of full preview
coverage. Existing provider-returned model/Search field deltas remain.

The lesson's source key-pattern scan across `app/`, `ingestion/`, and `infra/`
returned zero matching files. This is a targeted check, not a comprehensive
secret-scanning guarantee:

```bash
rg --files-with-matches -i 'api[-_]key|AccountKey=|SharedAccessSignature=|key[[:space:]]*=' \
  app/ ingestion/ infra/
```

Expected: no paths, exit code 1. Operational errors (exit code 2) are failures,
not evidence of no matches.

## Day 3 checkpoint — assisted

Completed technical verification with agent assistance on 2026-11-06.
Search Free and both approved model deployments are provisioned. Unaided mastery
was not assessed. At this checkpoint inference and embedding dimensions had not
been tested; Day 4 above now verifies the local embedding call. Application
runtime identity attachment and end-to-end inference remain Day 5 work.

- Search: `srch-agentops-dev-free-n6427cwl3zfzo`, Central India, Free tier,
  one replica and one partition. Endpoint:
  `https://srch-agentops-dev-free-n6427cwl3zfzo.search.windows.net`.
- Authentication: API-key authentication disabled; use Entra ID and scoped
  data-plane role assignments in Day 4. Free supports inbound RBAC but not a
  managed identity for outbound indexer access. No data-plane role assignments
  or content were created here.
- Code: [Search module](infra/modules/search.bicep), pinned management API
  `2025-05-01`, and [OpenAI module](infra/modules/openai.bicep), pinned API
  `2024-10-01`, are wired into the [full template](infra/main.bicep).
  `searchSku` defaults to `free` and permits only `free` or `basic`; both the
  entry point and module enforce the restriction. Semantic ranker remains
  disabled until its lesson.
- Deployment: `day03-ai` and `day03-ai-repeat` both returned `Succeeded`
  using the entire template. Twenty-eight live checks passed, including exact
  model versions, 10k TPM limits, keyless settings, and preserved Day 2/Search
  controls. Build/lint pass without warnings. Azure rejects out-of-range
  capacities; the earlier Search validation also rejected `standard`.
- Preview caveat: Day 2 entries and the OpenAI account report `NoChange`.
  What-if reports deletions of provider-returned model `currentCapacity`,
  default `raiPolicyName`, and Search `endpoint` fields omitted from the
  configuration. Successful repeated deployments and live read-back confirm
  the model capacities and endpoint remain. This is not a zero-delta preview.

### Approved OpenAI model selection

The learner approved GPT-4.1 mini on 2026-11-06 after Azure rejected the original
`gpt-4o-mini` version `2024-07-18` with `ServiceModelDeprecating`.
The original model also had zero Global Standard quota in the tested regions.
The approved replacement passed preflight and actual deployment in East US.

| Deployment name | Model version | Deployment SKU | Capacity | Verified token limit |
|---|---|---|---|---|
| `gpt-4.1-mini` | `2025-04-14` | `GlobalStandard` | 10 | 10,000 tokens / 60 seconds |
| `text-embedding-3-small` | `1` | `Standard` | 10 | 10,000 tokens / 60 seconds |

Account endpoint: `https://aoai-agentops-dev-n6427cwl3zfzo.openai.azure.com/`.
The account is `OpenAI` / `S0`, with API keys disabled and dynamic throttling
disabled. Both deployments use `NoAutoUpgrade`. Default capacities are 10,
with 10..30 bounds enforced at both the entry point and module. These selected
models use 1,000 TPM per capacity unit; do not assume that ratio for other models.
Quota limits rate, not accumulated spending. Day 4 provisions the scoped roles;
Day 5 must attach the application identity. Application request/token budgets
remain necessary.

The chat deployment writes answers; the embedding deployment supplies vectors.
The embedding client's intended default is 1,536 dimensions, to be verified
when inference is wired. The chat account is in East US while existing resources
remain in Central India. Global Standard inference can process globally; account
location is not a promise of regional inference residency.

At 10,000 questions/month with 2,500 input and 400 output tokens each, chat
cost is approximately USD 16.40, versus USD 6.15 at the original GPT-4o mini
rates. Embedding 5M tokens at the selected regional rate is approximately
USD 0.11. These estimates exclude tax, currency conversion, other workloads,
and future judge traffic; they are not hard spending limits.

Azure's [retirement schedule](https://learn.microsoft.com/en-us/azure/foundry/openai/concepts/model-retirement-schedule)
lists GPT-4.1 mini `2025-04-14` as deprecated with retirement on 2027-04-14.
Our subscription accepted deployment, but availability is not indefinite.
Review lifecycle monthly and plan an evaluated migration before retirement.
`NoAutoUpgrade` does not extend model support.

### Search tier migration

The service name includes the SKU intentionally. **Free cannot be upgraded to
Basic in place**. An approved `searchSku=basic` deployment creates a different,
paid service; it does not migrate indexes or switch clients. Rebuild/migrate
content, update clients, verify, then explicitly retire the old Free service.
Incremental deployments do not delete the old service. Do not select Basic
without a current regional price and budget review.

Applied on 2026-12-11 for Day 11: `searchSku=basic` deployment
`day11-search-basic` created active service
`srch-agentops-dev-basic-n6427cwl3zfzo` and retained the Free service for
rollback/comparison. Basic billing starts from this switch (prorated).

Sources: [Search tiers and tier changes](https://learn.microsoft.com/en-us/azure/search/search-sku-tier),
[Search RBAC](https://learn.microsoft.com/en-us/azure/search/search-security-enable-roles),
and [OpenAI quota](https://learn.microsoft.com/en-us/azure/ai-foundry/openai/how-to/quota?view=foundry-classic).

### Cost review — 2026-11-06

The project resource-group Month-to-Date `ActualCost` query initially returned
HTTP 429. A retry succeeded with **no charge rows**, so no top-cost resource
was available. This is not a verified zero bill: cost reporting can lag.
The forecast request failed with `FailedDependency` because cost training data
is empty; the forecast is **unavailable**, not zero. Recheck Cost Management
after usage data arrives. The subscription credit balance was not refreshed.

### Repeat the implemented checkpoint

These commands deploy the full infrastructure, including both approved models.
Confirm the intended subscription before applying:

```bash
az bicep build --file infra/main.bicep --stdout > /dev/null
az bicep lint --file infra/main.bicep
az deployment group validate -g rg-agentops-dev -n day03-ai \
  --template-file infra/main.bicep
az deployment group what-if -g rg-agentops-dev -n day03-ai \
  --template-file infra/main.bicep
az deployment group create -g rg-agentops-dev -n day03-ai \
  --template-file infra/main.bicep
az cognitiveservices account deployment list -g rg-agentops-dev \
  -n aoai-agentops-dev-n6427cwl3zfzo \
  --query '[].{name:name,state:properties.provisioningState,model:properties.model,sku:sku,rateLimits:properties.rateLimits}'
az search service show -g rg-agentops-dev \
  -n srch-agentops-dev-free-n6427cwl3zfzo \
  --query '{state:provisioningState,sku:sku.name,replicas:replicaCount,partitions:partitionCount,disableLocalAuth:disableLocalAuth,semantic:semanticSearch}'
```

Expected model read-back: both names/versions above, each `Succeeded`, capacity
`10`, and token rate `10000` per `60` seconds. Expected Search read-back:
`succeeded`, `free`, `1`, `1`, `true`, `disabled`.

## Day 2 infrastructure checkpoint

Completed with agent assistance on 2026-11-06; unaided mastery was not assessed.
Deployment `day02-core` succeeded in `rg-agentops-dev`. All four resources are
in Central India. Repeat deployment preview reports `NoChange` for all six
resource entries, including the Blob service and container.

The Day 2 modules cover storage, Key Vault, and monitoring; the
[Bicep entry point](infra/main.bicep) now also includes Day 3 Search and OpenAI.
Resource-group/environment-derived names are stable across
redeployments. SKU allow-lists exist at both entry-point and module boundaries.
Application Insights has no separate SKU parameter; its workspace controls log
billing. The 31-day retention and 1 GB/day workspace cap are fixed in code.

Storage requires HTTPS/TLS 1.2, disallows anonymous Blob and shared-key access,
and creates a private `corpus` container. Key Vault uses RBAC with no legacy
access policies or seeded secrets. Application Insights disables local
authentication: telemetry clients will need Entra authentication and the
appropriate role assignment. Storage/Key Vault data-plane role assignments
and application managed identities arrive in Day 4; do not work around missing
access by enabling keys or creating manual secrets.

Run from the repository root, after confirming the intended Azure subscription:

```bash
az account show --query '{name:name,state:state,isDefault:isDefault}'
az bicep build --file infra/main.bicep --stdout > /dev/null
az bicep lint --file infra/main.bicep
az deployment group validate --resource-group rg-agentops-dev \
  --name day02-core --template-file infra/main.bicep
az deployment group what-if --resource-group rg-agentops-dev \
  --name day02-core --template-file infra/main.bicep
# This command creates or updates billable project resources.
az deployment group create --resource-group rg-agentops-dev \
  --name day02-core --template-file infra/main.bicep
```

Independent read-back (expected deployment `Succeeded`, storage `Standard_LRS`
and `Hot`, vault RBAC `true`, workspace retention `31` and daily cap `1`):

```bash
az deployment group show -g rg-agentops-dev -n day02-core \
  --query properties.provisioningState
az storage account show -g rg-agentops-dev -n stn6427cwl3zfzo \
  --query '{sku:sku.name,tier:accessTier,publicBlobs:allowBlobPublicAccess,sharedKeys:allowSharedKeyAccess}'
az keyvault show -g rg-agentops-dev -n kv-n6427cwl3zfzo \
  --query '{sku:properties.sku.name,rbac:properties.enableRbacAuthorization}'
az monitor log-analytics workspace show -g rg-agentops-dev \
  -n log-agentops-dev-n6427cwl3zfzo \
  --query '{sku:sku.name,retention:retentionInDays,dailyCapGb:workspaceCapping.dailyQuotaGb,id:id}'
az resource show -g rg-agentops-dev \
  --resource-type Microsoft.Insights/components \
  -n appi-agentops-dev-n6427cwl3zfzo --api-version 2020-02-02 \
  --query '{workspace:properties.WorkspaceResourceId,disableLocalAuth:properties.DisableLocalAuth}'
```

The returned Application Insights workspace ID must equal the workspace's ID.
Names above describe this deployment; use deployment outputs for another
resource group or environment.

## Day 1 checkpoint

Agent-written factual summary; unaided mastery has not been assessed.

- Built: local repository scaffold and secret-file exclusions.
- Verified toolchain: Azure CLI 2.91.0, Docker CLI 29.1.3, Python 3.14.4,
  Node 22.22.1, Git 2.53.0, GitHub CLI 2.46.0. The Docker CLI cannot access
  its daemon in this environment; the Container Apps `--source` flow documents
  an Oryx fallback when Docker is unavailable.
- Installed the Azure CLI `containerapp` extension 1.3.0b5 (preview) for the
  Day 1 tutorial. Deployed the FastAPI sample after approval and verified the
  home page and form response over HTTP. Its isolated temporary resource group
  was deleted and confirmed absent; the temporary local clone was removed.
- Verified Azure access: the expected subscription is active; Azure CLI
  successfully obtained a management access token without displaying the token.
- Verified credit: subscription overview shows INR 12.50K starting credit
  (rounded), INR 12,479.94 remaining, and the billing period ending 2026-11-09.
  These subscription-wide figures include existing workloads, not just this project.
- Created and verified the empty `rg-agentops-dev` resource group in Central India.
- Created and verified the INR 10,000 calendar-month resource-group budget with
  six actual/forecast notifications. The spending limit was not changed.
- Git checkpoint: use `git status` and `git log` to verify the local branch and
  commit. Configure a Git author identity if needed for later commits.
