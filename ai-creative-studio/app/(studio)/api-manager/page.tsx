"use client";
import { Plus } from "lucide-react";
import Link from "next/link";
import useSWR from "swr";
import { useLocale, useT } from "@/components/i18n";
import { ProviderStatus, type ProviderView } from "@/components/provider-form";
import { Badge, Button, Empty, ErrorNote, LinkButton, Loading, PageHeader, useAction } from "@/components/ui";
import { api } from "@/lib/client";
import type { Preset } from "@/lib/providers/registry";

export default function ApiManager() {
  const t = useT(); const locale = useLocale(); const { run, busy } = useAction();
  const { data, error, mutate } = useSWR<{ providers: ProviderView[]; presets: Preset[] }>("/api/admin/providers", api);
  const free = data?.presets.filter((p) => p.type !== "custom" && !data.providers.some((x) => x.adapter_type === p.type)) ?? [];
  return (
    <>
      <PageHeader title={t("Pengurus API", "API manager")} intro={t("Kunci disulitkan pada pelayan dan tidak pernah dipaparkan semula.", "Keys are encrypted on the server and never shown again.")}><LinkButton look="primary" icon={<Plus size={17} />} href="/api-manager/new">{t("Tambah API", "Add API")}</LinkButton></PageHeader>
      {error ? <ErrorNote error={error} retry={() => mutate()} /> : !data ? <Loading /> : <>
        {data.providers.length ? <ul className="divide-y divide-line/60 rounded-2xl bg-panel">{data.providers.map((p) => (
          <li key={p.id} className="flex flex-wrap items-center gap-x-6 gap-y-3 p-4 sm:p-5">
            <Link href={`/api-manager/${p.id}`} className="min-w-56 flex-1 rounded-lg"><span className="flex flex-wrap items-center gap-2"><span className="font-title text-lg">{p.name}</span><ProviderStatus provider={p} />{p.isDefaultImage && <Badge>{t("Lalai gambar", "Image default")}</Badge>}{p.isDefaultText && <Badge>{t("Lalai teks", "Text default")}</Badge>}</span>
              <span className="mt-1 block text-sm text-mute">{p.models.find((m) => m.is_default)?.model_id ?? p.models[0]?.model_id ?? t("Tiada model", "No models")}{p.credential && <>, {t("kunci", "key")} <span className="tabular-nums">{p.credential.masked}</span></>}</span>
              <span className="block text-[13px] text-mute">{p.last_tested_at ? `${t("Diuji", "Tested")} ${new Date(p.last_tested_at).toLocaleString(locale === "ms" ? "ms-MY" : "en-GB")}` : t("Belum pernah diuji", "Never tested")}{p.recentErrors.length > 0 && `, ${p.recentErrors.length} ${t("ralat terkini", "recent errors")}`}</span></Link>
            <div className="flex flex-wrap gap-2"><Button busy={busy === p.id} onClick={() => run(p.id, async () => { await api(`/api/admin/providers/${p.id}/test`, "POST", {}); await mutate(); })}>{t("Uji sambungan", "Test connection")}</Button>
              <Button look="ghost" onClick={() => run("e", async () => { await api(`/api/admin/providers/${p.id}`, "PATCH", { enabled: !p.enabled }); await mutate(); })}>{p.enabled ? t("Matikan", "Disable") : t("Aktifkan", "Enable")}</Button><LinkButton look="ghost" href={`/api-manager/${p.id}`}>{t("Urus", "Manage")}</LinkButton></div></li>))}</ul>
          : <Empty title={t("Belum ada API disambungkan", "No API connected yet")} action={<LinkButton look="primary" href="/api-manager/new?type=gemini">{t("Tambah Google Gemini", "Add Google Gemini")}</LinkButton>}>{t("Satu kunci Gemini sudah cukup untuk menjana gambar, mengedit gambar dan menulis cerita.", "One Gemini key is enough to generate images, edit images and write stories.")}</Empty>}
        {free.length > 0 && <section className="mt-9"><h2 className="mb-3 text-xl">{t("Penyedia yang disokong", "Supported providers")}</h2><div className="flex flex-wrap gap-2">{free.map((p) => <LinkButton key={p.type} icon={<Plus size={16} />} href={`/api-manager/new?type=${p.type}`}>{p.label}</LinkButton>)}<LinkButton look="ghost" icon={<Plus size={16} />} href="/api-manager/new?type=custom">{t("API tersuai", "Custom API")}</LinkButton></div></section>}
      </>}
    </>
  );
}
