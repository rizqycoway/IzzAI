"use client";
import { Trash2 } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import useSWR from "swr";
import { useLocale, usePick, useT } from "@/components/i18n";
import { Empty, ErrorNote, IconButton, LinkButton, Loading, PageHeader, RatioShape, TextField, useAction } from "@/components/ui";
import { api, type AssetView, type Project } from "@/lib/client";
import { STYLES } from "@/lib/prompt/options";

export default function Projects() {
  const t = useT(); const pick = usePick(); const locale = useLocale(); const { run, confirm } = useAction(); const [search, setSearch] = useState("");
  const { data, error, mutate } = useSWR<(Project & { sceneCount: number; doneCount: number; image: AssetView | null })[]>("/api/projects", api);
  const shown = data?.filter((p) => p.title.toLowerCase().includes(search.trim().toLowerCase()));
  return (
    <>
      <PageHeader title={t("Sejarah projek", "Project history")}><LinkButton look="primary" href="/projects/new">{t("Mula projek baharu", "Start a new project")}</LinkButton></PageHeader>
      {error ? <ErrorNote error={error} retry={() => mutate()} /> : !data ? <Loading /> : !data.length ? <Empty title={t("Belum ada projek", "No projects yet")} action={<LinkButton look="primary" href="/projects/new">{t("Cipta projek", "Create project")}</LinkButton>} /> : <>
        <div className="mb-5 max-w-sm"><TextField label={t("Cari projek", "Search projects")} type="search" value={search} onChange={setSearch} /></div>
        {!shown!.length && <p className="text-mute">{t(`Tiada projek sepadan dengan "${search}".`, `No project matches "${search}".`)}</p>}
        <ul className="divide-y divide-line/60">{shown!.map((p) => (
          <li key={p.id} className="flex items-center gap-2"><Link href={`/projects/${p.id}`} className="flex min-w-0 flex-1 items-center gap-4 rounded-lg p-3 hover:bg-panel">
            <span className="flex size-16 shrink-0 items-center justify-center overflow-hidden rounded-md bg-panel text-line">{p.image ? <img src={p.image.thumbUrl} alt="" className="size-full object-cover" /> : <RatioShape ratio={p.ratio} size={30} />}</span>
            <span className="min-w-0"><span className="block truncate font-title text-lg">{p.title}</span><span className="block text-sm text-mute">{pick(STYLES.find((s) => s.id === p.style)?.label ?? { ms: p.style, en: p.style })}, {p.doneCount}/{p.sceneCount} {t("babak siap", "scenes done")}</span></span>
            <time className="ml-auto hidden shrink-0 text-sm text-mute sm:block">{new Date(p.updated_at).toLocaleDateString(locale === "ms" ? "ms-MY" : "en-GB")}</time></Link>
            <IconButton label={t(`Padam ${p.title}`, `Delete ${p.title}`)} onClick={async () => {
              if (await confirm({ title: t(`Padam "${p.title}"?`, `Delete "${p.title}"?`), body: t("Semua babaknya akan dipadam. Gambar kekal dalam galeri anda.", "All its scenes will be deleted. The images stay in your gallery."), action: t("Padam projek", "Delete project") })) run("d", async () => { await api(`/api/projects/${p.id}`, "DELETE"); mutate(); }, t("Projek dipadam", "Project deleted"));
            }}><Trash2 size={17} /></IconButton></li>
        ))}</ul></>}
    </>
  );
}
