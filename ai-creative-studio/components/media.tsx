"use client";
import { ImagePlus, Upload, X } from "lucide-react";
import { useRef, useState } from "react";
import useSWR from "swr";
import { api, uploadImage, type AssetView } from "@/lib/client";
import { useT } from "./i18n";
import { Button, Dialog, Empty, ErrorNote, IconButton, Loading, useAction } from "./ui";

export function UploadButton({ onDone, meta, multiple, look, label }: { onDone: (a: AssetView[]) => void; meta?: { projectId?: string; characterId?: string }; multiple?: boolean; look?: "primary" | "soft"; label?: string }) {
  const t = useT(); const { run, busy } = useAction();
  const input = useRef<HTMLInputElement>(null);
  return (
    <>
      <input ref={input} type="file" accept="image/png,image/jpeg,image/webp" multiple={multiple} className="sr-only" tabIndex={-1} aria-hidden onChange={async (e) => {
        const files = [...(e.target.files ?? [])].slice(0, 8);
        e.target.value = "";
        const done = await run("upload", async () => { const out: AssetView[] = []; for (const f of files) out.push(await uploadImage(f, meta)); return out; });
        if (done?.length) onDone(done);
      }} />
      <Button look={look} busy={!!busy} icon={<Upload size={17} />} onClick={() => input.current?.click()}>{busy ? t("Memuat naik", "Uploading") : label ?? t("Muat naik", "Upload")}</Button>
    </>
  );
}

export function GalleryPicker({ open, onClose, onPick }: { open: boolean; onClose: () => void; onPick: (a: AssetView) => void }) {
  const t = useT();
  const { data, error, mutate } = useSWR<{ items: AssetView[] }>(open ? "/api/media" : null, api);
  return (
    <Dialog open={open} onClose={onClose} title={t("Pilih gambar", "Choose an image")} wide>
      <div className="mb-4"><UploadButton onDone={(a) => { onPick(a[0]); onClose(); }} /></div>
      {error ? <ErrorNote error={error} retry={() => mutate()} /> : !data ? <Loading /> : !data.items.length ? <Empty title={t("Galeri anda masih kosong", "Your gallery is still empty")}>{t("Muat naik gambar untuk mula.", "Upload an image to start.")}</Empty> : (
        <div className="flex flex-wrap gap-2">{data.items.map((a) => <button key={a.id} className="h-36 overflow-hidden rounded-md hover:opacity-80" onClick={() => { onPick(a); onClose(); }} aria-label={a.title || t("Gambar", "Image")}><img src={a.thumbUrl} alt="" className="h-full w-auto" loading="lazy" /></button>)}</div>
      )}
    </Dialog>
  );
}

export function ReferencePicker({ value, onChange, max }: { value: AssetView[]; onChange: (v: AssetView[]) => void; max: number }) {
  const t = useT(); const [open, setOpen] = useState(false);
  return (
    <div>
      <p className="mb-1.5 text-sm font-medium">{t("Gambar rujukan", "Reference images")}</p>
      <div className="flex flex-wrap gap-2">
        {value.map((a) => (
          <div key={a.id} className="relative"><img src={a.thumbUrl} alt={a.title} className="h-24 w-auto rounded-md" />
            <IconButton label={t(`Buang ${a.title}`, `Remove ${a.title}`)} className="absolute -right-2 -top-2 !size-8 bg-ink text-cream" onClick={() => onChange(value.filter((x) => x.id !== a.id))}><X size={15} /></IconButton></div>
        ))}
        {value.length < max && <button type="button" className="frame flex h-24 w-20 flex-col items-center justify-center gap-1 text-[13px] text-mute hover:text-cream" onClick={() => setOpen(true)}><ImagePlus size={19} />{t("Tambah", "Add")}</button>}
      </div>
      <p className="mt-1.5 text-[13px] text-mute">{max ? t("Bantu penjana mengekalkan rupa, gaya atau objek.", "Helps keep a look, style or object the same.") : t("Model ini tidak menerima gambar rujukan.", "This model doesn't take reference images.")}</p>
      <GalleryPicker open={open} onClose={() => setOpen(false)} onPick={(a) => !value.some((x) => x.id === a.id) && onChange([...value, a].slice(0, max))} />
    </div>
  );
}

/** Pictures side by side at one height and their own true shape, like frames on a contact strip. */
export function Strip({ items, onOpen, height = 208 }: { items: AssetView[]; onOpen: (a: AssetView) => void; height?: number }) {
  return (
    <ul className="flex flex-wrap gap-2.5 after:grow-[99]">
      {items.map((a) => (
        <li key={a.id} className="min-w-0" style={{ flexGrow: a.width / a.height, flexBasis: (a.width / a.height) * height, maxWidth: (a.width / a.height) * height * 1.5 }}>
          <button className="group block w-full overflow-hidden rounded-md bg-card" onClick={() => onOpen(a)} aria-label={a.title}><img src={a.thumbUrl} alt={a.title} width={a.width} height={a.height} loading="lazy" className="h-auto w-full transition-opacity group-hover:opacity-85" /></button>
        </li>
      ))}
    </ul>
  );
}

