import type { Metadata } from "next";
import { cookies } from "next/headers";
import type { ReactNode } from "react";
import { LocaleProvider } from "@/components/i18n";
import { FeedbackProvider } from "@/components/ui";
import "./globals.css";

export const metadata: Metadata = { title: { default: "AI Creative Studio", template: "%s | AI Creative Studio" }, description: "Tukar idea anda menjadi cerita bergambar." };

export default async function RootLayout({ children }: { children: ReactNode }) {
  const locale = (await cookies()).get("locale")?.value === "en" ? "en" : "ms";
  return <html lang={locale}><body><LocaleProvider locale={locale}><FeedbackProvider>{children}</FeedbackProvider></LocaleProvider></body></html>;
}
