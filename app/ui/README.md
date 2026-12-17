# AgentOps UI

Next.js 16 App Router + React 19 + TypeScript. The browser uses MSAL's
authorization-code/PKCE flow; access tokens remain in memory. A same-origin
route forwards only the API bearer token to a fixed, configured backend.
The UI has no Search, OpenAI, or Blob permissions. Its Azure identity only
pulls its image from ACR.

## Local development

From the repository root, start the API as described in the
[project README](../../README.md), then:

```bash
npm ci --prefix app/ui
API_BASE_URL=http://127.0.0.1:8000 UI_AUTH_MODE=local \
  NEXT_TELEMETRY_DISABLED=1 npm run dev --prefix app/ui
```

Local mode is explicit and allowed only with a loopback backend. Bind the
development API to loopback; do not expose an unauthenticated API publicly.

For Entra authentication, omit `UI_AUTH_MODE`, and set the UI process's
`UI_AUTH_CLIENT_ID`, `API_AUTH_CLIENT_ID`, and `API_AUTH_TENANT_ID`. Register
`http://localhost:3000/auth` as a SPA redirect URI for the UI client and
grant delegated access to the API's `access_as_user` scope. The API keeps
its existing allowed-user and scope checks. No client secret is needed.
Cloud hosting requires the corresponding HTTPS `/auth` redirect URI.

## Verify

```bash
npm run typecheck --prefix app/ui
NEXT_TELEMETRY_DISABLED=1 npm run build --prefix app/ui
```

For a reproducible local browser test without model charges:

```bash
.venv/bin/python -m tests.serve_ui_fixture \
  --feedback-path /tmp/agentops-ui-feedback.jsonl
API_BASE_URL=http://127.0.0.1:18765 UI_AUTH_MODE=local \
  NEXT_TELEMETRY_DISABLED=1 npm run dev --prefix app/ui -- --hostname 127.0.0.1 --port 18766
```

Open `http://127.0.0.1:18766`, ask a question, expand a citation, select a
correctness label and reason, and save. Check the named JSONL file for the
record. Azure responses are mocked in this fixture; this proves UI wiring
and local persistence, not deployed identity, retrieval quality, or Blob access.
Stop both test servers afterward and remove only the named fixture file.
