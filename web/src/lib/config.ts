// NEXT_PUBLIC_* values are fixed at build/start time; restart `npm run dev` after changing .env.local.
export const config = {
  apiBaseUrl: process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000",
  tenantId: process.env.NEXT_PUBLIC_TENANT_ID ?? "",
  clientId: process.env.NEXT_PUBLIC_CLIENT_ID ?? "",
  apiScope: process.env.NEXT_PUBLIC_API_SCOPE ?? "",
  redirectUri: process.env.NEXT_PUBLIC_REDIRECT_URI ?? "http://localhost:3000",
};

/** Permission the user accepts at sign-in, so the backend can call the Copilot Studio agent for them (On-Behalf-Of).
 *  Microsoft Graph Sites.Read.All (dropdowns read live from SharePoint) is NOT asked here: in this tenant it needs
 *  admin consent, which an admin grants once for everyone in Entra (API permissions > Grant admin consent). */
export const CONSENT_SCOPES = ["https://api.powerplatform.com/CopilotStudio.Copilots.Invoke"];

export function missingSettings(): string[] {
  return (
    [
      ["NEXT_PUBLIC_TENANT_ID", config.tenantId],
      ["NEXT_PUBLIC_CLIENT_ID", config.clientId],
      ["NEXT_PUBLIC_API_SCOPE", config.apiScope],
    ] as const
  )
    .filter(([, v]) => !v)
    .map(([k]) => k);
}
