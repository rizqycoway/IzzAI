"use client";
import { useRouter } from "next/navigation";
import { useState } from "react";
import useSWR from "swr";
import { api, type AssetView, type Project } from "@/lib/client";
import { useT } from "./i18n";
import { Button, Dialog, LinkButton, SelectField, useAction } from "./ui";

export function SendToScene({ asset, onClose }: { asset: AssetView | null; onClose: () => void }) {
  const t = useT(); const router = useRouter(); const { run, busy } = useAction();
  const { data: projects } = useSWR<Project[]>(asset ? "/api/projects" : null, api);
  const [chosen, setProject] = useState("");
  const project = chosen || projects?.[0]?.id;
  return (
    <Dialog open={!!asset} onClose={onClose} title={t("Hantar ke pembina babak", "Send to scene builder")}>
      {projects && !projects.length ? <><p className="mb-4 text-mute">{t("Cipta projek dahulu, kemudian hantar gambar ini semula.", "Create a project first, then send this image again.")}</p><LinkButton look="primary" href="/projects/new">{t("Cipta projek", "Create project")}</LinkButton></> : <div className="space-y-5">
        <SelectField label={t("Tambah sebagai babak baharu dalam", "Add as a new scene in")} value={project ?? ""} onChange={setProject}>{projects?.map((p) => <option key={p.id} value={p.id}>{p.title}</option>)}</SelectField>
        <Button look="primary" busy={!!busy} disabled={!project} onClick={() => run("send", async () => {
          await api(`/api/media/${asset!.id}`, "PATCH", { project_id: project });
          await api(`/api/projects/${project}/scenes`, "POST", { scenes: [{ title: asset!.title.slice(0, 160), image_prompt: asset!.prompt.slice(0, 6000), image_asset_id: asset!.id }] });
          router.push(`/scenes?project=${project}`);
        })}>{t("Tambah babak", "Add scene")}</Button></div>}
    </Dialog>
  );
}
