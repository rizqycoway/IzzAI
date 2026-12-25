"use client";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useState, type FormEvent } from "react";
import { api, ApiError } from "@/lib/client";
import { useLocale, usePick, useT } from "./i18n";
import { Mark } from "./shell";
import { Button, TextField } from "./ui";

export function AuthForm({ mode }: { mode: "login" | "signup" | "forgot" | "reset" }) {
  const t = useT(); const pick = usePick(); const locale = useLocale();
  const notice = useSearchParams().get("notice");
  const [form, setForm] = useState({ email: "", password: "", displayName: "" });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(notice === "link" ? t("Pautan itu sudah tamat tempoh atau dibuka dalam pelayar lain. Minta pautan baharu.", "That link has expired or was opened in another browser. Request a new one.") : null);
  const [sent, setSent] = useState<string | null>(null);
  const set = (key: keyof typeof form) => (value: string) => setForm((f) => ({ ...f, [key]: value }));
  const copy = {
    login: [t("Log masuk", "Log in"), t("Sambung cerita anda.", "Pick up your story.")],
    signup: [t("Cipta akaun", "Create account"), t("Tukar idea anda menjadi cerita bergambar.", "Turn your ideas into visual stories.")],
    forgot: [t("Hantar pautan", "Send link"), t("Kami akan menghantar pautan untuk menetapkan kata laluan baharu.", "We'll email you a link to set a new password.")],
    reset: [t("Simpan kata laluan", "Save password"), t("Pilih kata laluan baharu.", "Choose a new password.")],
  }[mode];

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true); setError(null);
    try {
      const { email, password, displayName } = form;
      if (mode === "forgot") { await api("/api/auth/forgot", "POST", { email }); setSent(t("Jika akaun itu wujud, pautan sudah dihantar. Semak e-mel anda.", "If that account exists, a link is on its way. Check your email.")); }
      else if (mode === "reset") { await api("/api/auth/password", "POST", { password }); window.location.assign("/dashboard"); return; }
      else {
        const r = await api<{ signedIn?: boolean }>(`/api/auth/${mode}`, "POST", mode === "signup" ? { email, password, displayName } : { email, password });
        if (mode === "login" || r.signedIn) { window.location.assign("/dashboard"); return; }
        setSent(t("Semak e-mel anda dan buka pautan pengesahan untuk mula.", "Check your email and open the confirmation link to start."));
      }
    } catch (err) { setError(err instanceof ApiError ? pick(err.text) : String(err)); }
    setBusy(false);
  }
  const swap = () => { document.cookie = `locale=${locale === "ms" ? "en" : "ms"};path=/;max-age=31536000;samesite=lax`; window.location.reload(); };

  return (
    <main className="flex min-h-dvh items-center justify-center p-4">
      <div className="frame w-full max-w-md px-6 py-10 sm:px-10">
        <div className="mb-8 flex items-center gap-3"><Mark /><span className="font-title text-xl">AI Creative Studio</span></div>
        <h1 className="mb-6 text-2xl">{copy[1]}</h1>
        {sent ? <p role="status" className="rounded-xl bg-good/15 px-4 py-3 text-good">{sent}</p> : (
          <form onSubmit={submit} className="space-y-4">
            {mode === "signup" && <TextField label={t("Nama", "Name")} value={form.displayName} onChange={set("displayName")} autoComplete="name" maxLength={80} />}
            {mode !== "reset" && <TextField label={t("E-mel", "Email")} type="email" required value={form.email} onChange={set("email")} autoComplete="email" />}
            {mode !== "forgot" && <TextField label={t("Kata laluan", "Password")} type="password" required minLength={mode === "login" ? undefined : 8} value={form.password} onChange={set("password")} autoComplete={mode === "login" ? "current-password" : "new-password"} hint={mode === "login" ? undefined : t("Sekurang-kurangnya 8 aksara.", "At least 8 characters.")} />}
            {error && <p role="alert" className="text-sm text-bad">{error}</p>}
            <Button type="submit" look="primary" busy={busy} className="w-full">{copy[0]}</Button>
          </form>
        )}
        <div className="mt-6 flex flex-wrap justify-between gap-x-5 gap-y-2 text-sm text-mute [&_a]:underline [&_a]:underline-offset-4 [&_a:hover]:text-cream">
          {mode === "login" ? <><Link href="/signup">{t("Cipta akaun baharu", "Create an account")}</Link><Link href="/forgot-password">{t("Terlupa kata laluan", "Forgot password")}</Link></> : <Link href="/login">{t("Kembali ke log masuk", "Back to log in")}</Link>}
          <button className="underline underline-offset-4 hover:text-cream" onClick={swap}>{locale === "ms" ? "English" : "Bahasa Melayu"}</button>
        </div>
      </div>
    </main>
  );
}
