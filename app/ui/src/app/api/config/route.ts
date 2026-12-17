export const dynamic = "force-dynamic";

export function GET() {
  const { UI_AUTH_MODE, UI_AUTH_CLIENT_ID, API_AUTH_TENANT_ID, API_AUTH_CLIENT_ID, API_BASE_URL } = process.env;
  const localBackend = API_BASE_URL && /^http:\/\/(127\.0\.0\.1|localhost):[0-9]+\/?$/.test(API_BASE_URL);
  if (UI_AUTH_MODE === "local" && localBackend) {
    return Response.json({ auth: null }, { headers: { "Cache-Control": "no-store" } });
  }
  const uuid = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
  if (
    !UI_AUTH_CLIENT_ID || !uuid.test(UI_AUTH_CLIENT_ID)
    || !API_AUTH_TENANT_ID || !uuid.test(API_AUTH_TENANT_ID)
    || !API_AUTH_CLIENT_ID || !uuid.test(API_AUTH_CLIENT_ID)
  ) {
    console.error("UI authentication configuration is incomplete.");
    return Response.json({ detail: "UI authentication is not configured." }, { status: 503 });
  }
  return Response.json({
    auth: {
      clientId: UI_AUTH_CLIENT_ID, tenantId: API_AUTH_TENANT_ID,
      scope: `api://${API_AUTH_CLIENT_ID}/access_as_user`,
    },
  }, { headers: { "Cache-Control": "no-store" } });
}
