import type { Metadata } from "next";
import "./globals.css";
import { Navbar } from "@/components/layout/Navbar";
import { Footer } from "@/components/layout/Footer";
import { SyntheticBanner } from "@/components/layout/SyntheticBanner";

export const metadata: Metadata = {
  title: "AVISHKAR 2026 | Antimicrobial Resistance Prediction",
  description:
    "Clinical research ML prototype for early estimation of Multidrug Resistance (MDR) and CLSI-aligned antimicrobial resistance profiles.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="min-h-screen flex flex-col font-sans bg-slate-50 text-slate-900">
        <Navbar />
        <SyntheticBanner />
        <main className="flex-1">{children}</main>
        <Footer />
      </body>
    </html>
  );
}
