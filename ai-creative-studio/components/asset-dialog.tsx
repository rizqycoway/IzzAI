"use client";
import { Copy, Download, PencilRuler, Trash2 } from "lucide-react";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import useSWR, { useSWRConfig } from "swr";
import { api, type AssetView, type Project } from "@/lib/client";
import { useLocale, useT } from "./i18n";
import { download } from "./jobs";
import { Button, Dialog, SelectField, TextField, useAction } from "./ui";

export function AssetDialog({ asset, onClose }: { asset: AssetView | null; onClose: () => void }) {
  const t = useT(); const locale = useLocale(); const router = useRouter(); const { mutate } = useSWRConfig();
  const { run, busy, confirm } = useAction();
  const { data: projects } = useSWR<Project[]>(asset ? "/api/projects" : null, api);
  const [title, setTitle] = useState(""); const [project, setProject] = useState("");
  useEffect(() => { setTitle(asset?.title ?? ""); setProject(asset?.project_id ?? ""); }, [asset]);
  const refresh = () => mutate((k) => typeof k === "string" && /^\/api\/(media|dashboard|projects|characters)/.test(k));
  if (!asset) return <Dialog open={false} onClose={onClose} title="">{null}</Dialog>;
  const changed = title !== asset.title || project !== (asset.project_id ?? "");
  return (
    <Dialog open onClose={onClose} title={asset.title || t("Gambar", "Image")} wide>
      <div className="grid gap-6 lg:grid-cols-[1fr_300px]">
        <img src={asset.url} alt={asset.title} width={asset.width} height={asset.height} className="mx-auto max-h-[70dvh] w-auto max-w-full object-contain" />
        <div className="space-y-4">
          <div className="flex flex-wrap gap-2">
            <Button look="primary" icon={<Download size={17} />} onClick={() => download(asset.id)}>{t("Muat turun", "Download")}</Button>
            <Button icon={<PencilRuler size={17} />} onClick={() => router.push(`/image-editor?asset=${asset.id}`)}>{t("Edit", "Edit")}</Button>
          </div>
          <TextField label={t("Nama", "Name")} value={title} onChange={setTitle} maxLength={200} />
          <SelectField label={t("Projek", "Project")} value={project} onChange={setProject}><option value="">{t("Tiada projek", "No project")}</option>{projects?.map((p) => <option key={p.id} value={p.id}>{p.title}</option>)}</SelectField>
          {changed && <Button busy={busy === "save"} onClick={() => run("save", async () => { await api(`/api/media/${asset.id}`, "PATCH", { title, project_id: project || null }); refresh(); onClose(); }, t("Perubahan disimpan", "Changes saved"))}>{t("Simpan perubahan", "Save changes")}</Button>}
          <dl className="space-y-1.5 border-t border-line pt-4 text-[13px] text-mute">
            <div>{asset.width} × {asset.height} px, {(asset.bytes / 1048576).toFixed(1)} MB</div>
            {asset.provider_name && <div>{asset.provider_name} {asset.model_id}</div>}
            <div>{new Date(asset.created_at).toLocaleString(locale === "ms" ? "ms-MY" : "en-GB")}</div>
            {asset.prompt && <details><summary>{t("Lihat prompt", "Show prompt")}</summary><p className="mt-1 whitespace-pre-wrap">{asset.prompt}</p></details>}
          </dl>
          <div className="flex flex-wrap gap-2 border-t border-line pt-4">
            <Button look="ghost" busy={busy === "copy"} icon={<Copy size={16} />} onClick={() => run("copy", async () => { await api(`/api/media/${asset.id}/duplicate`, "POST", {}); refresh(); }, t("Salinan dibuat", "Copy made"))}>{t("Salin", "Duplicate")}</Button>
            <Button look="danger" icon={<Trash2 size={16} />} onClick={async () => {
              if (!(await confirm({ title: t("Padam gambar ini?", "Delete this image?"), body: t("Fail akan dipadam dari storan dan tidak boleh dipulihkan.", "The file will be removed from storage and can't be recovered."), action: t("Padam gambar", "Delete image") }))) return;
              await run("delete", async () => { await api(`/api/media/${asset.id}`, "DELETE"); refresh(); onClose(); }, t("Gambar dipadam", "Image deleted"));
            }}>{t("Padam", "Delete")}</Button>
          </div>
        </div>
      </div>
    </Dialog>
  );
}
