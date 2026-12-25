"use client";
import { useEffect, useState } from "react";
import useSWR from "swr";
import { usePick, useT } from "@/components/i18n";
import { Button, Choices, ErrorNote, Loading, OptionSelect, PageHeader, Panel, RatioPicker, SelectField, Switch, TextField, useAction } from "@/components/ui";
import { api, type Candidate, type Profile } from "@/lib/client";
import { QUALITIES, STYLES } from "@/lib/prompt/options";

export default function Settings() {
  const t = useT(); const pick = usePick(); const { run, busy, toast } = useAction();
  const { data, error, mutate } = useSWR<Profile>("/api/me", api); const { data: models } = useSWR<Candidate[]>("/api/providers", api);
  const [f, setF] = useState<Profile | null>(null); const [pw, setPw] = useState("");
  useEffect(() => { if (data) setF((x) => x ?? data); }, [data]);
  if (error) return <ErrorNote error={error} retry={() => mutate()} />;
  if (!f || !data) return <Loading />;
  const set = <K extends keyof Profile>(k: K) => (v: Profile[K]) => setF({ ...f, [k]: v });
  const providers = [...new Map((models ?? []).filter((m) => !m.tasks.includes("text")).map((m) => [m.providerId, m.providerName]))];
  return (
    <div className="max-w-2xl"><PageHeader title={t("Tetapan", "Settings")} />
      <form className="space-y-6" onSubmit={(e) => { e.preventDefault(); run("save", async () => {
        const { display_name, language, default_provider_id, default_ratio, default_style, default_quality, auto_fallback } = f;
        await api("/api/me", "PATCH", { display_name, language, default_provider_id, default_ratio, default_style, default_quality, auto_fallback });
        if (language !== data.language) window.location.reload(); else { await mutate(); toast(t("Tetapan disimpan", "Settings saved")); }
      }); }}>
        <Panel className="space-y-5"><h2 className="text-lg">{t("Profil", "Profile")}</h2><TextField label={t("Nama paparan", "Display name")} value={f.display_name} onChange={set("display_name")} maxLength={80} /><p className="text-sm text-mute">{f.email}</p>
          <Choices label={t("Bahasa", "Language")} value={f.language} onChange={(v) => set("language")(v as Profile["language"])} options={[{ id: "ms", label: "Bahasa Melayu" }, { id: "en", label: "English" }]} /></Panel>
        <Panel className="space-y-5"><h2 className="text-lg">{t("Pilihan lalai", "Defaults")}</h2>
          <SelectField label={t("Penyedia gambar", "Image provider")} value={f.default_provider_id ?? ""} onChange={(v) => set("default_provider_id")(v || null)}><option value="">{t("Ikut pilihan pentadbir", "Use the administrator's choice")}</option>{providers.map(([id, name]) => <option key={id} value={id}>{name}</option>)}</SelectField>
          <RatioPicker value={f.default_ratio} onChange={(v) => set("default_ratio")(v as Profile["default_ratio"])} /><OptionSelect label={t("Gaya visual", "Visual style")} options={STYLES} value={f.default_style} onChange={set("default_style")} />
          <Choices label={t("Kualiti", "Quality")} value={f.default_quality} onChange={(v) => set("default_quality")(v as Profile["default_quality"])} options={QUALITIES.map((q) => ({ id: q.id, label: pick(q.label) }))} />
          <Switch label={t("Tukar penyedia secara automatik jika gagal", "Switch provider automatically on failure")} hint={t("Jika dimatikan, studio bertanya dahulu kerana penyedia lain mungkin mengenakan caj berbeza.", "When off, the studio asks first because another provider may charge differently.")} checked={f.auto_fallback} onChange={set("auto_fallback")} /></Panel>
        <Button type="submit" look="primary" busy={busy === "save"}>{t("Simpan tetapan", "Save settings")}</Button>
      </form>
      <Panel className="mt-8"><form onSubmit={async (e) => { e.preventDefault(); if (await run("pw", async () => { await api("/api/auth/password", "POST", { password: pw }); return true; }, t("Kata laluan ditukar", "Password changed"))) setPw(""); }}><h2 className="mb-4 text-lg">{t("Tukar kata laluan", "Change password")}</h2><TextField label={t("Kata laluan baharu", "New password")} type="password" autoComplete="new-password" minLength={8} value={pw} onChange={setPw} hint={t("Sekurang-kurangnya 8 aksara.", "At least 8 characters.")} /><Button type="submit" className="mt-4" busy={busy === "pw"} disabled={pw.length < 8}>{t("Tukar kata laluan", "Change password")}</Button></form></Panel>
    </div>
  );
}
