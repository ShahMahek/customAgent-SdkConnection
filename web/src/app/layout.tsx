import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Client Meeting Brief",
  description: "Prepare a one-page client meeting brief from Atlas data with a Copilot Studio agent.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
