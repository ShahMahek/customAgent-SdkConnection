"use client";

import { AuthProvider } from "./AuthProvider";
import { Wizard } from "./Wizard";

export default function App() {
  return (
    <AuthProvider>
      <Wizard />
    </AuthProvider>
  );
}
