# Day 5 — Walking skeleton — live completion from a container

**Week 1 · Long build · 2–3 hrs** · Month 1 — Production RAG

## Objective
Deploy a minimal FastAPI app to Container Apps that returns a live gpt-4.1-mini completion through managed identity — verified by `curl` to the public URL returning a model completion, with the app seeing no key.

**Verified implementation adjustment (2026-11-07):** Day 5 is assisted under
the authenticated alternative. Initial /32-restricted HTTPS attempts failed,
and IP discovery was unstable. The deployed Entra JWT gate was verified before
explicitly enabling dynamic networks: valid API token → real completion;
missing/malformed token → 401. Public HTTPS cold/warm calls and actual telemetry
now pass. This deliberately replaces anonymous caller access with authenticated
caller access; it does not replace the app's managed identity.
See the [public verification evidence](../../../README.md#public-authenticated-coldwarm-evidence).

## Why this exists
If this works, the whole platform works: image build, registry, container environment, identity, model call. Every later feature is then 'just code.' This is 4C/ID's whole-task principle — the system runs end-to-end in trivial form by the end of Week 1.

## Retrieval warm-up (closed-book, 8–12 min)
1. **Yesterday (Day 4):** state its objective and its verification in one sentence each — from memory, guide closed.
2. **3 days ago (Day 2):** one generative item — write the key command, schema, or rule from that day without looking.
3. **Prediction:** predict the output/behaviour of today's first build step before you run it. Write the prediction down.
4. Tag every answer with a confidence (0–100%) *before* checking. Answers + one-line explanations come after all attempts — a miss on a prerequisite for today changes today's plan now, per the opening routine.

## Prerequisite check
Re-run Day 4's independent verification ("Keyless access — managed identity + RBAC") before starting. If it no longer passes, the environment has rotted — repair it first and compress today's objective; do not stack new work on a broken base.

## Core concept
**Completion problem:** Day 1's tutorial was the worked example of this exact deploy flow. Today the tutorial is closed; you reproduce the flow on your own app with only the tutorial's command *names* available as a reference card. Blanks you can't fill are diagnostic: note them, they set Day 6's warm-up.

## Build steps
Expected output is stated *before* you run each step. If you see something else, stop and check the failure table below.

### Step 1 — Write the skeleton app
FastAPI with two routes: `GET /health` → `{"status":"ok"}`, and `POST /complete` → one AOAI chat completion via `DefaultAzureCredential`, returning the text + token usage.
Keep a stable system-prompt prefix first, then variable user input. Automatic
[prompt caching](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/prompt-caching)
depends on a sufficiently long matching prefix; these short smoke prompts do
not demonstrate cache hits. Cached-input pricing is model-specific, not
universally half price. Report the returned cached-token count rather than
assuming a discount.

The implemented local API limits input to 2,000 trimmed characters, output to
128 tokens, one in-flight generation per process, and no SDK retries.
See the [current checkpoint](../../../README.md#day-5-checkpoint--assisted)
for local run commands and verification evidence. `finish_reason: "length"`
explicitly reports truncation; health is liveness, not a billable model probe.

**Expected output:** Local run: `/health` 200; `/complete` returns a completion when run with your CLI identity.

### Step 2 — Containerise + push
Dockerfile (slim Python base, non-root user), build via `az acr build` to an
approved ACR Basic registry. Current public Central India retail is
INR 15.8651/day (INR 491.82 for 31 days), plus builds and applicable overages.
Review the [hosting scenarios](../../../README.md#hosting-cost-review)
before creating infrastructure; registry charges continue when the app scales
to zero. Local Docker daemon access is currently denied; cloud builds `cu1`
and `cu4` succeeded without changing host permissions. The immutable
JWT-capable `cu4` image is deployed.

**Expected output:** Image listed in ACR; build log shows no secrets baked into layers.

### Step 3 — Deploy to Container Apps
Create/use the Container Apps environment and attach Day 4's user-assigned app
identity, which already has the resource-scoped OpenAI role. Select its client
ID for the managed-identity credential; do not rely on the developer CLI login
or create another principal without assigning its own roles. Use scale-to-zero
(min replicas 0 — accept the cold start) and external ingress. Price and obtain
approval for the required new paid infrastructure before creating it.
The [implemented deployment source](../../../infra/modules/hosting.bicep) is
disabled by default, uses Consumption only and max replicas 1, and permits
HTTPS ingress from one explicitly approved IPv4 /32 by default. The deployed
authenticated alternative explicitly enables dynamic source networks only
after verifying the JWT gate; a nonempty auth client ID is also required by the
template. The template cannot inspect an image to prove its guard.
Bootstrap hosting first;
then build the image and deploy by its registry digest. Disabling the parameter
later does not tear down resources under incremental deployment.

**Expected output:** App URL assigned; first `curl /health` may take ~30s cold — that delay is expected behaviour, not a failure.

For a cold **completion** measurement, observe zero replicas again after any
health check, then call completion first. The verified run observed zero at
00:49:12Z, measured completion at 24,388 ms, and an immediate warm repeat at
1,563 ms. Model-call times alone were 2,871/901 ms, not full user-visible latency.

### Step 4 — Call it like a user
`curl -X POST <url>/complete` with a fixed test prompt. Record latency + usage from the response and App Insights.

For the optional authenticated alternative, enable the JWT-capable image and
all three auth settings while retaining /32 restrictions. Obtain a delegated
API token through interactive Entra sign-in/consent; do not paste it into chat,
store it in the repository, put it in a URL, or forward it to OpenAI. Verify
unauthorized requests make no model call before explicitly allowing dynamic
source networks. This rollout and public verification have now passed; the
earlier AADSTS65001 resolved on a normal token retry without any consent-grant
operation. The exact cause of that resolution was not established.

**Expected output:** Completion text returned over public HTTPS; App Insights shows the request trace. Note the cold vs warm latency difference in your log — you'll quote it in Week 3.
The trace exporter must authenticate with the app identity and its scoped
`Monitoring Metrics Publisher` role because local ingestion authentication is
disabled. Export request status, token counts, and latency, not prompt/answer
bodies or authorization headers. Local in-memory trace tests are not proof of
actual Application Insights ingestion.

## Common failure modes

| Symptom | Cause | Fix |
|---|---|---|
| Model-call 403 after caller authorization | Container's identity lacks the model role (Day 4's prediction, arriving on schedule) | Assign the role to the *app's* principal ID; fixed when the same curl succeeds with no code change |
| Plain external `403 RBAC: access denied`, but internal completion works | Ingress or an intermediary may reject before the application; this is not proof of missing OpenAI permissions | Inspect source restrictions and HTTP diagnostics; do not add model roles or open ingress speculatively |
| API-scope token acquisition returns `AADSTS65001` | Interactive sign-in/consent is required | Have the user complete the legitimate consent flow; do not bypass it with programmatic consent grants |
| Image runs locally, crashes in Container Apps | Port mismatch: app listens on 8000, ingress targets another port | Align target port in Bicep/app config; fixed when /health answers on the public URL |
| Cold start looks like a hang | Scale-to-zero doing its job | Wait 30–60s and retry before debugging anything; fixed when you can state cold vs warm latency from measurement |

## Independent verification (checkpoint)
From a machine/network with no Azure login context beyond the public URL: `curl` `/health` → ok, `curl` `/complete` → a real gpt-4.1-mini completion. If it only works from your logged-in shell in a way that could be borrowing your identity, it doesn't count.

**Authenticated alternative, explicitly different from the original:** the
external client holds only a delegated token for this API, not an OpenAI token
or Azure SDK credential context. Health succeeds; missing/invalid caller
tokens fail without inference; an authorized API token yields a real completion
over HTTPS using the server's managed identity. Observe zero replicas before
the first completion, then measure cold/warm calls and match actual App Insights
traces. Loopback-only success, unit tests, and rejected 403 timings do not
fulfill this external checkpoint.

## Unaided probe (closed-guide)
State your confidence (0–100%) before checking each answer.

1. Generative recall: the deploy sequence (build → push → deploy/update) from memory, in order, with the command names.
2. Transfer: your app needs a second route calling AI Search next week. What identity/role work is needed — and what, specifically, is *not* needed?
3. Calibration: before testing, write your predicted cold-start latency. Compare with measured. Log the gap — calibration is tracked all month.

## Definition of done
- [x] All build steps completed with expected outputs matched
- [x] Independent verification passed under the explicit authenticated alternative
- [ ] Optional unaided probe: not requested; required for mastery, not the assisted technical checkpoint
- [x] Project left deployed with JWT enforcement and min 0/max 1; checkpoint documented
- [x] Log entry written and PROGRESS.md updated

No commit/push was requested, so source remains uncommitted. Publication and
unaided assessment are separate opt-in steps under
[the learning agreement](../../HOW-WE-LEARN.md).

## Log entry prompt
Write your own 3 lines — *what I built / what broke and why / what I still can't do unaided* — then set this day's status in PROGRESS.md (`assisted` if any step was demonstrated for you, `mastered` only when the probe passed unaided).

## Preview of tomorrow
Tomorrow: corpus day — clone kubernetes/website pinned to a release branch, scope Concepts + Tasks, count pages, upload to Blob. Prep: ~2 GB free disk.
