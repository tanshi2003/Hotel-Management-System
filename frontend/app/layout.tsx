import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Haven | Hotel & Travel",
  description: "Discover exceptional stays and plan memorable journeys with Haven.",
  icons: { icon: [{ url: "/icon.svg", type: "image/svg+xml" }] },
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
