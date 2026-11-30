import { config } from "./config";
import type { BriefRequest, BriefResponse, ClientsResponse, ConnectionCheck } from "./types";

/** Returns the signed-in user's bearer token for our Python API. */
export type TokenGetter = () => Promise<string | null>;

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

async function call<T>(path: string, getToken: TokenGetter, init?: RequestInit): Promise<T> {
  const token = await getToken();
  let res: Response;
  try {
    res = await fetch(`${config.apiBaseUrl}${path}`, {
      ...init,
      headers: {
        "Content-Type": "application/json",
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...init?.headers,
      },
    });
  } catch {
    throw new ApiError(0, `Cannot reach the API at ${config.apiBaseUrl}. Is the Python backend running?`);
  }
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail ?? body);
    } catch {
      /* not JSON */
    }
    throw new ApiError(res.status, detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  connectionCheck: (t: TokenGetter) => call<ConnectionCheck>("/api/connection-check", t),
  clients: (t: TokenGetter) => call<ClientsResponse>("/api/clients", t),
  brief: (t: TokenGetter, body: BriefRequest) =>
    call<BriefResponse>("/api/brief", t, { method: "POST", body: JSON.stringify(body) }),
  /** Send the user's Allow/Cancel on the one-time consent card; the agent then continues the brief. */
  briefConsent: (t: TokenGetter, conversationId: string, data: Record<string, unknown>) =>
    call<BriefResponse>("/api/brief/consent", t, { method: "POST", body: JSON.stringify({ conversationId, data }) }),
};
