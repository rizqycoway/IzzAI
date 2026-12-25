"use client";
import { Clapperboard, PackageOpen } from "lucide-react";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import useSWR from "swr";
import { AssetDialog } from "@/components/asset-dialog";
import { useT } from "@/components/i18n";
import { Strip, UploadButton } from "@/components/media";
import { ProjectForm, type ProjectFields } from "@/components/project-form";
import { Button, ErrorNote, LinkButton, Loading, PageHeader, Panel, useAction } from "@/components/ui";
import { api, type AssetView, type Project, type Scene } from "@/lib/client";
import { exportProject } from "@/lib/export";

export default function ProjectPage() {
  const t = useT(); const { id } = useParams<{ id: string }>(); const { run, busy } = useAction();
  const { data, error, mutate } = useSWR<{ project: Project; scenes: Scene[]; assets: AssetView[] }>(`/api/projects/${id}`, api);
  const [form, setForm] = useState<ProjectFields | null>(null); const [open, setOpen] = useState<AssetView | null>(null); const [progress, setProgress] = useState("");
  useEffect(() => { if (data && !form) { const { title, description, category, style, ratio } = data.project; setForm({ title, description, category, style, ratio }); } }, [data, form]);
  if (error) return <ErrorNote error={error} retry={() => mutate()} />;
  if (!data || !form) return <Loading />;
  return (
    <>
      <PageHeader title={data.project.title} intro={data.project.description}>
        <Button icon={<PackageOpen size={17} />} busy={busy === "export"} onClick={() => run("export", () => exportProject(id, (a, b) => setProgress(`${a}/${b}`)), t("Projek dieksport", "Project exported"))}>{busy === "export" ? `${t("Mengeksport", "Exporting")} ${progress}` : t("Eksport projek", "Export project")}</Button>
        <LinkButton look="primary" icon={<Clapperboard size={17} />} href={`/scenes?project=${id}`}>{t("Buka papan cerita", "Open storyboard")}</LinkButton>
      </PageHeader>
      <div className="grid gap-8 lg:grid-cols-[1fr_380px]">
        <section className="min-w-0"><div className="mb-4 flex items-center justify-between"><h2 className="text-xl">{t("Gambar projek", "Project images")}</h2><UploadButton multiple meta={{ projectId: id }} onDone={() => mutate()} /></div>
          {data.assets.length ? <Strip items={data.assets} onOpen={setOpen} /> : <p className="text-mute">{t("Gambar yang dijana untuk babak akan berkumpul di sini.", "Images generated for the scenes will collect here.")}</p>}</section>
        <Panel className="self-start"><h2 className="mb-4 text-lg">{t("Butiran projek", "Project details")}</h2><ProjectForm value={form} onChange={setForm} />
          <Button className="mt-5" look="primary" busy={busy === "save"} disabled={!form.title.trim()} onClick={() => run("save", async () => { await api(`/api/projects/${id}`, "PATCH", form); mutate(); }, t("Butiran disimpan", "Details saved"))}>{t("Simpan butiran", "Save details")}</Button></Panel>
      </div>
      <AssetDialog asset={open} onClose={() => setOpen(null)} />
    </>
  );
}
