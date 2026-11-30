"use client";

import {
  EventType,
  InteractionRequiredAuthError,
  PublicClientApplication,
  type AuthenticationResult,
} from "@azure/msal-browser";
import { MsalProvider, useIsAuthenticated, useMsal } from "@azure/msal-react";
import { createContext, useCallback, useContext, useMemo, type ReactNode } from "react";
import { config, CONSENT_SCOPES, missingSettings } from "@/lib/config";
import type { TokenGetter } from "@/lib/api";

interface AuthState {
  userName: string;
  userEmail: string;
  getToken: TokenGetter;
  signOut: () => void;
}

const AuthContext = createContext<AuthState | null>(null);

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside <AuthProvider>");
  return ctx;
}

let msalInstance: PublicClientApplication | null = null;
function getMsal(): PublicClientApplication {
  if (!msalInstance) {
    msalInstance = new PublicClientApplication({
      auth: {
        clientId: config.clientId,
        authority: `https://login.microsoftonline.com/${config.tenantId}`,
        redirectUri: config.redirectUri,
      },
      cache: { cacheLocation: "sessionStorage" },
    });
    msalInstance.addEventCallback((e) => {
      if (e.eventType === EventType.LOGIN_SUCCESS && e.payload) {
        msalInstance!.setActiveAccount((e.payload as AuthenticationResult).account);
      }
    });
  }
  return msalInstance;
}

/** Token for our Python API. */
const apiRequest = () => ({ scopes: [config.apiScope] });
/** At sign-in also ask consent for Copilot Studio and SharePoint (read), so the backend's On-Behalf-Of exchange works. */
const loginRequest = () => ({ scopes: [config.apiScope], extraScopesToConsent: CONSENT_SCOPES });

function SignedInGate({ children }: { children: ReactNode }) {
  const { instance, accounts, inProgress } = useMsal();
  const isAuthenticated = useIsAuthenticated();
  const account = instance.getActiveAccount() ?? accounts[0] ?? null;

  const getToken = useCallback<TokenGetter>(async () => {
    if (!account) throw new Error("Not signed in.");
    try {
      const r = await instance.acquireTokenSilent({ ...apiRequest(), account });
      return r.accessToken;
    } catch (err) {
      if (err instanceof InteractionRequiredAuthError) {
        await instance.acquireTokenRedirect({ ...loginRequest(), account });
      }
      throw err;
    }
  }, [instance, account]);

  const state = useMemo<AuthState | null>(
    () =>
      account
        ? {
            userName: account.name ?? account.username,
            userEmail: account.username,
            getToken,
            // Sign out of THIS app only: MSAL clears its stored passes and the sign-in screen shows again.
            // onRedirectNavigate: () => false stops the trip to Microsoft's sign-out page, so the user's
            // Microsoft session stays and "Sign in with Microsoft" brings them straight back (no password).
            signOut: () =>
              instance.logoutRedirect({
                account,
                onRedirectNavigate: () => false,
              }),
          }
        : null,
    [account, getToken, instance],
  );

  if (!isAuthenticated || !state) {
    const busy = inProgress !== "none";
    return (
      <div className="signin">
        <div className="signin-logo" aria-hidden>◆</div>
        <h1>Client Meeting Brief</h1>
        <p>Prepare a one-page brief for your next client meeting from Atlas data, in a few clicks.</p>
        <button className="btn primary btn-lg" disabled={busy} onClick={() => instance.loginRedirect(loginRequest())}>
          {busy ? "Signing in…" : "Sign in with Microsoft"}
        </button>
        <p className="small muted">Use your work account. The brief is prepared by the Copilot Studio agent with your own SharePoint access.</p>
      </div>
    );
  }
  return <AuthContext.Provider value={state}>{children}</AuthContext.Provider>;
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const missing = missingSettings();
  if (missing.length) {
    return (
      <div className="signin">
        <h1>Sign-in is not configured</h1>
        <p>Add these to <code>web/.env.local</code> and restart <code>npm run dev</code>:</p>
        <ul>{missing.map((m) => <li key={m}><code>{m}</code></li>)}</ul>
      </div>
    );
  }
  return (
    <MsalProvider instance={getMsal()}>
      <SignedInGate>{children}</SignedInGate>
    </MsalProvider>
  );
}
