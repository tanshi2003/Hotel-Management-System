import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "HAVEN | Hotels & Escapes",
  description: "Find extraordinary stays, mountain escapes and thoughtful places to pause with Haven Hotels & Escapes.",
  icons: { icon: [{ url: process.env.GITHUB_PAGES === "true" ? "/Hotel-Management-System/icon.svg" : "/icon.svg", type: "image/svg+xml" }] },
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
