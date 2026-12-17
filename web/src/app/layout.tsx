import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Staywise | Hotel & Travel",
  description: "Discover stays, manage reservations and plan better trips with Voyage AI.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
