"use client";
import { useEffect, useState } from "react";
import useSWR from "swr";
import { AssetDialog } from "@/components/asset-dialog";
import { useT } from "@/components/i18n";
import { Strip, UploadButton } from "@/components/media";
import { Button, Choices, Empty, ErrorNote, LinkButton, PageHeader, SelectField, TextField } from "@/components/ui";
import { api, type AssetView, type Project } from "@/lib/client";

export default function Gallery() {
  const t = useT(); const [kind, setKind] = useState("all"); const [sort, setSort] = useState("newest"); const [text, setText] = useState(""); const [search, setSearch] = useState(""); const [project, setProject] = useState(""); const [page, setPage] = useState(0); const [open, setOpen] = useState<AssetView | null>(null);
  useEffect(() => { const id = setTimeout(() => { setSearch(text); setPage(0); }, 300); return () => clearTimeout(id); }, [text]);
  const { data: projects } = useSWR<Project[]>("/api/projects", api);
  const query = new URLSearchParams({ kind, sort, search, project: kind === "projects" ? project : "", page: String(page) });
  const { data, error, mutate } = useSWR<{ items: AssetView[]; total: number; pageSize: number }>(`/api/media?${query}`, api, { keepPreviousData: true });
  const filtered = kind !== "all" || search || project; const pages = data ? Math.ceil(data.total / data.pageSize) : 0;
  return (
    <>
      <PageHeader title={t("Galeri saya", "My gallery")} intro={data ? `${data.total} ${t("gambar", "images")}` : " "}><UploadButton multiple onDone={() => mutate()} label={t("Muat naik gambar", "Upload images")} /></PageHeader>
      <div className="mb-6 flex flex-wrap items-end gap-4">
        <Choices label={t("Tunjuk", "Show")} value={kind} onChange={(v) => { setKind(v); setPage(0); }} options={[["all", t("Semua", "All")], ["images", t("Dijana", "Generated")], ["characters", t("Watak", "Characters")], ["references", t("Rujukan", "References")], ["projects", t("Projek", "Projects")]].map(([id, label]) => ({ id, label }))} />
        {kind === "projects" && <div className="w-52"><SelectField label={t("Projek", "Project")} value={project} onChange={(v) => { setProject(v); setPage(0); }}><option value="">{t("Semua projek", "All projects")}</option>{projects?.map((p) => <option key={p.id} value={p.id}>{p.title}</option>)}</SelectField></div>}
        <div className="min-w-48 flex-1"><TextField label={t("Cari nama atau prompt", "Search name or prompt")} type="search" value={text} onChange={setText} /></div>
        <div className="w-40"><SelectField label={t("Susun", "Sort")} value={sort} onChange={setSort}><option value="newest">{t("Terbaharu", "Newest")}</option><option value="oldest">{t("Terlama", "Oldest")}</option><option value="title">{t("Nama", "Name")}</option></SelectField></div>
      </div>
      {error ? <ErrorNote error={error} retry={() => mutate()} /> : !data ? <div className="develop h-72 rounded-xl" /> : data.items.length ? <Strip items={data.items} onOpen={setOpen} height={240} />
        : filtered ? <Empty title={t("Tiada gambar sepadan", "No matching images")} action={<Button onClick={() => { setKind("all"); setText(""); setProject(""); }}>{t("Buang penapis", "Clear filters")}</Button>} /> : <Empty title={t("Galeri anda masih kosong", "Your gallery is still empty")} action={<LinkButton look="primary" href="/image-generator">{t("Jana gambar", "Generate an image")}</LinkButton>} />}
      {pages > 1 && <nav aria-label={t("Halaman", "Pages")} className="mt-8 flex items-center justify-center gap-4"><Button disabled={!page} onClick={() => setPage(page - 1)}>{t("Sebelum", "Previous")}</Button><span className="text-sm text-mute">{page + 1} / {pages}</span><Button disabled={page + 1 >= pages} onClick={() => setPage(page + 1)}>{t("Seterusnya", "Next")}</Button></nav>}
      <AssetDialog asset={open} onClose={() => setOpen(null)} />
    </>
  );
}
