import type { Metadata } from "next";
import { Geist } from "next/font/google";
import "./globals.css";
import { AuthProvider } from "@/components/auth-provider";
import { LanguageProvider } from "@/components/language-provider";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const sourceRevision = process.env.VERCEL_GIT_COMMIT_SHA ?? "";

export const metadata: Metadata = {
  title: "Employees | MyHR",
  description: "MyHR employee management",
  other: sourceRevision.length === 40 && /^[0-9a-f]{40}$/.test(sourceRevision)
    ? { "myhr-source-revision": sourceRevision }
    : undefined,
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${geistSans.variable} h-full antialiased`}>
      <body className="min-h-full flex flex-col">
        <LanguageProvider><AuthProvider>{children}</AuthProvider></LanguageProvider>
      </body>
    </html>
  );
}
