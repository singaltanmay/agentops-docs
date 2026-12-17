"use client";

import { useEffect, useState, type FormEvent } from "react";
import { InteractionRequiredAuthError, PublicClientApplication } from "@azure/msal-browser";

type Citation = { chunk_id: string; section_path: string[] };
type Answer = { answer: string; citations: Citation[]; answerable: boolean };
type Chunk = Citation & { content: string; source_url: string; title: string };
type Config = {
  auth: { clientId: string; tenantId: string; scope: string } | null;
};
type Result = { question: string; answer: Answer; requestId: string; traceId: string };

function message(error: unknown): string {
  return error instanceof Error ? error.message : "The request failed.";
}

async function checked(response: Response): Promise<Response> {
  if (!response.ok) {
    throw new Error(`Request failed (HTTP ${response.status}). Check the API configuration or retry.`);
  }
  return response;
}

export default function Home() {
  const [config, setConfig] = useState<Config | null>(null);
  const [auth, setAuth] = useState<PublicClientApplication | null>(null);
  const [signedIn, setSignedIn] = useState(false);
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState<Result | null>(null);
  const [chunks, setChunks] = useState<Record<string, Chunk>>({});
  const [label, setLabel] = useState("wrong");
  const [reason, setReason] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  useEffect(() => {
    let active = true;
    async function initialize() {
      const response = await checked(await fetch("/api/config", { cache: "no-store" }));
      const settings: Config = await response.json();
      if (settings.auth) {
        const client = new PublicClientApplication({
          auth: {
            clientId: settings.auth.clientId,
            authority: `https://login.microsoftonline.com/${settings.auth.tenantId}`,
            redirectUri: `${window.location.origin}/auth`,
          },
          cache: { cacheLocation: "memoryStorage" },
        });
        await client.initialize();
        if (active) setAuth(client);
      }
      if (active) setConfig(settings);
    }
    initialize().catch((failure: unknown) => { if (active) setError(message(failure)); });
    return () => { active = false; };
  }, []);

  async function headers(): Promise<HeadersInit> {
    if (!config) throw new Error("Application configuration is not ready.");
    if (!config.auth) return { "Content-Type": "application/json" };
    const account = auth?.getActiveAccount();
    if (!auth || !account) throw new Error("Sign in before using the assistant.");
    const request = { scopes: [config.auth.scope], account };
    let token;
    try {
      token = await auth.acquireTokenSilent(request);
    } catch (failure) {
      if (!(failure instanceof InteractionRequiredAuthError)) throw failure;
      token = await auth.acquireTokenPopup(request);
    }
    return { "Content-Type": "application/json", Authorization: `Bearer ${token.accessToken}` };
  }

  async function perform(action: () => Promise<void>) {
    setBusy(true);
    setError("");
    setNotice("");
    try { await action(); } catch (failure) { setError(message(failure)); }
    finally { setBusy(false); }
  }

  async function signIn() {
    await perform(async () => {
      if (!auth || !config?.auth) throw new Error("Authentication is not ready.");
      const login = await auth.loginPopup({ scopes: [config.auth.scope] });
      auth.setActiveAccount(login.account);
      setSignedIn(true);
    });
  }

  async function ask(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    await perform(async () => {
      setResult(null);
      setChunks({});
      setReason("");
      const response = await checked(await fetch("/api/backend/ask", {
        method: "POST", headers: await headers(), body: JSON.stringify({ question }),
      }));
      const answer: Answer = await response.json();
      const requestId = response.headers.get("X-Request-ID");
      if (!requestId) throw new Error("The API did not return a request correlation ID.");
      setResult({
        question, answer, requestId,
        traceId: response.headers.get("X-Trace-ID") ?? "unavailable",
      });
    });
  }

  async function expand(citation: Citation) {
    await perform(async () => {
      const response = await checked(await fetch(
        `/api/backend/chunks?chunk_id=${encodeURIComponent(citation.chunk_id)}`,
        { headers: await headers(), cache: "no-store" },
      ));
      const chunk: Chunk = await response.json();
      if (chunk.chunk_id !== citation.chunk_id) throw new Error("Citation resolution mismatch.");
      setChunks((previous) => ({ ...previous, [citation.chunk_id]: chunk }));
    });
  }

  async function saveFeedback(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    await perform(async () => {
      if (!result) throw new Error("Ask a question before submitting feedback.");
      const response = await checked(await fetch("/api/backend/feedback", {
        method: "POST", headers: await headers(),
        body: JSON.stringify({
          request_id: result.requestId, question: result.question, answer: result.answer.answer,
          chunk_ids: result.answer.citations.map((citation) => citation.chunk_id), label, reason,
        }),
      }));
      const saved: { feedback_id: string } = await response.json();
      setNotice(`Feedback saved: ${saved.feedback_id}`);
    });
  }

  const ready = config !== null && (!config.auth || signedIn);
  return (
    <main>
      <header>
        <p className="eyebrow">AgentOps Workbench</p>
        <h1>Kubernetes answers, with evidence</h1>
        <p>Answers use retrieved documentation. A valid citation is not proof that an answer is correct.</p>
        <p>Experimental retrieval baseline; final selection awaits answer-quality review.</p>
        {config?.auth ? (
          <button type="button" disabled={!auth || busy || signedIn} onClick={signIn}>
            {signedIn ? "Signed in" : "Sign in with Microsoft"}
          </button>
        ) : config && <p className="notice">Local development mode: API caller authentication is not configured.</p>}
      </header>
      {error && <p role="alert" className="error">{error}</p>}
      {notice && <p role="status" className="notice">{notice}</p>}
      <form onSubmit={ask}>
        <label htmlFor="question">Question</label>
        <textarea id="question" required maxLength={2000} value={question}
          onChange={(event) => setQuestion(event.target.value)} disabled={busy} rows={4} />
        <button disabled={!ready || busy || !question.trim()}>{busy ? "Working..." : "Ask"}</button>
      </form>
      {result && <section aria-labelledby="answer-heading">
        <h2 id="answer-heading">{result.answer.answerable ? "Answer" : "Insufficient evidence"}</h2>
        <p className="answer">{result.answer.answer}</p>
        <h3>Citations</h3>
        {!result.answer.citations.length && <p>No supporting citations.</p>}
        {result.answer.citations.map((citation) => {
          const chunk = chunks[citation.chunk_id];
          const source = chunk && /^https:\/\/(kubernetes\.io\/|github\.com\/kubernetes\/website\/blob\/)/.test(chunk.source_url)
            ? chunk.source_url : null;
          return <article key={citation.chunk_id}>
            <p>{citation.section_path.join(" / ")}</p>
            <code>{citation.chunk_id}</code>
            {chunk ? <details open>
              <summary>{chunk.title}</summary>
              <pre>{chunk.content}</pre>
              {source && <a href={source} target="_blank" rel="noopener noreferrer">Open source documentation</a>}
            </details> : <button type="button" disabled={busy} onClick={() => expand(citation)}>
              Expand citation
            </button>}
          </article>;
        })}
        <p className="metadata">Request: {result.requestId}<br />Trace: {result.traceId}</p>
        <form onSubmit={saveFeedback}>
          <h3>Label this answer</h3>
          <p>Feedback stores the question, answer, cited IDs, label, and reason.</p>
          <label htmlFor="label">Correctness</label>
          <select id="label" value={label} onChange={(event) => setLabel(event.target.value)} disabled={busy}>
            <option value="correct">Correct</option>
            <option value="partial">Partial</option>
            <option value="wrong">Wrong</option>
          </select>
          <label htmlFor="reason">Reason</label>
          <input id="reason" required maxLength={200} value={reason}
            onChange={(event) => setReason(event.target.value)} disabled={busy} />
          <button disabled={busy || !reason.trim()}>Save feedback</button>
        </form>
      </section>}
      <footer>
        <p>Documentation excerpts: The Kubernetes Authors,{" "}
          <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noopener noreferrer">
            CC BY 4.0
          </a>. Parsed and split into passages; each citation links to its source.
        </p>
      </footer>
    </main>
  );
}
