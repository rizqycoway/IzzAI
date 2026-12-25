"use client";
import { createContext, useContext, type ReactNode } from "react";
import type { Bilingual } from "@/lib/errors";

export type Locale = "ms" | "en";
const LocaleContext = createContext<Locale>("ms");
export const LocaleProvider = ({ locale, children }: { locale: Locale; children: ReactNode }) => <LocaleContext.Provider value={locale}>{children}</LocaleContext.Provider>;
export const useLocale = () => useContext(LocaleContext);

/** t("Simpan", "Save") keeps both languages side by side, so one can't be changed without seeing the other. */
export function useT() {
  const locale = useLocale();
  return (ms: string, en: string) => (locale === "ms" ? ms : en);
}
export function usePick() {
  const locale = useLocale();
  return (text: Bilingual) => text[locale];
}
