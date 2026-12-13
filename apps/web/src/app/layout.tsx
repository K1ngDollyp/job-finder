import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Remote Job Aggregator",
  description: "Single-user remote job aggregator and application tracker",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
