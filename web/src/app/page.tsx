"use client";

import dynamic from "next/dynamic";

// MSAL and Adaptive Cards need the browser, so the app renders only on the client.
const App = dynamic(() => import("@/components/App"), {
  ssr: false,
  loading: () => <p className="boot">Loading…</p>,
});

export default function Page() {
  return <App />;
}
