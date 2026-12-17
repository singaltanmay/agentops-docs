import { NextRequest } from "next/server";

export const dynamic = "force-dynamic";

async function forward(request: NextRequest, context: RouteContext<"/api/backend/[operation]">) {
  const { operation } = await context.params;
  const methods: Record<string, string> = { ask: "POST", chunks: "GET", feedback: "POST", health: "GET" };
  if (methods[operation] !== request.method) {
    return Response.json({ detail: "Unsupported operation." }, { status: 405 });
  }
  const configured = process.env.API_BASE_URL;
  if (!configured) {
    console.error("API_BASE_URL is not configured.");
    return Response.json({ detail: "API endpoint is not configured." }, { status: 503 });
  }
  let base: URL;
  try { base = new URL(configured); } catch {
    console.error("Invalid API_BASE_URL.");
    return Response.json({ detail: "Invalid API endpoint configuration." }, { status: 503 });
  }
  const local = base.protocol === "http:" && ["localhost", "127.0.0.1"].includes(base.hostname);
  const azure = base.protocol === "https:" && base.hostname.endsWith(".azurecontainerapps.io");
  if (
    (!local && !azure) || base.username || base.password || base.search || base.hash
    || base.pathname !== "/" || (azure && base.port && base.port !== "443")
  ) {
    console.error("API_BASE_URL must be an approved account origin.");
    return Response.json({ detail: "Invalid API endpoint configuration." }, { status: 503 });
  }
  const target = new URL(`/${operation}`, base);
  if (operation === "chunks") {
    const id = request.nextUrl.searchParams.get("chunk_id");
    if (!id || id.length > 1000) return Response.json({ detail: "Invalid chunk ID." }, { status: 400 });
    target.searchParams.set("chunk_id", id);
  }
  const headers = new Headers({ "Content-Type": "application/json" });
  const authorization = request.headers.get("Authorization");
  if (authorization) headers.set("Authorization", authorization);
  const body = request.method === "POST" ? await request.text() : undefined;
  if (body && new TextEncoder().encode(body).length > 64000) {
    return Response.json({ detail: "Request too large." }, { status: 413 });
  }
  let upstream: Response;
  try {
    upstream = await fetch(target, {
      method: request.method, headers, body, cache: "no-store", redirect: "error",
      signal: AbortSignal.timeout(120000),
    });
  } catch {
    console.error("API proxy connection failed.");
    return Response.json({ detail: "API connection failed." }, { status: 502 });
  }
  const resultHeaders = new Headers({
    "Content-Type": upstream.headers.get("Content-Type") ?? "application/json",
    "Cache-Control": "no-store",
  });
  for (const name of ["X-Request-ID", "X-Trace-ID", "Retry-After", "WWW-Authenticate"]) {
    const value = upstream.headers.get(name);
    if (value) resultHeaders.set(name, value);
  }
  return new Response(await upstream.arrayBuffer(), { status: upstream.status, headers: resultHeaders });
}

export { forward as GET, forward as POST };
