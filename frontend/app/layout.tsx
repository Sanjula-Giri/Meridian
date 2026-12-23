import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Regional Sales Performance | Meridian Retail Group",
  description:
    "An end-to-end regional sales analytics workspace: cleaned data, exploratory analysis, interactive KPIs and charts, and a Power BI build kit.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
