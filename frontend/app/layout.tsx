import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Sunset Point Hotel | A Stay Worth Remembering",
  description: "Discover Sunset Point Hotel, thoughtful hospitality, beautiful rooms and memorable stays.",
  icons: { icon: [{ url: process.env.GITHUB_PAGES === "true" ? "/Hotel-Management-System/icon.svg" : "/icon.svg", type: "image/svg+xml" }] },
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
