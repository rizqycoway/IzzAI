"use client";
import { Copy, Plus, Sparkles, Star, Trash2 } from "lucide-react";
import { useEffect, useState } from "react";
import useSWR from "swr";
import { usePick, useT } from "@/components/i18n";
import { generate, JobCard, useJobs } from "@/components/jobs";
import { UploadButton } from "@/components/media";
import { Button, Empty, ErrorNote, Loading, OptionSelect, PageHeader, Panel, TextArea, TextField, useAction } from "@/components/ui";
import { api, type AssetView, type Character } from "@/lib/client";
import { characterSheet } from "@/lib/prompt/compose";
import { phrase, STYLES } from "@/lib/prompt/options";

const BLANK = { name: "", description: "", age: "", face: "", hair: "", clothing: "", accessories: "", personality: "", style: "cinematic" };
type Form = typeof BLANK;
const toForm = (c: Character): Form => Object.fromEntries(Object.keys(BLANK).map((k) => [k, c[k as keyof Form]])) as Form;

export default function Characters() {
  const t = useT(); const { data, error, mutate } = useSWR<Character[]>("/api/characters", api); const [id, setId] = useState<string | null>(null);
  return (
    <>
      <PageHeader title={t("Studio watak", "Character studio")} intro={t("Huraian dan gambar utama watak dihantar bersama setiap babak, supaya rupanya kekal sama.", "A character's description and main image go along with every scene, so they keep the same look.")}>
        <Button look="primary" icon={<Plus size={17} />} onClick={() => setId("new")}>{t("Cipta watak", "Create character")}</Button></PageHeader>
      {error ? <ErrorNote error={error} retry={() => mutate()} /> : !data ? <Loading /> : (
        <div className="grid gap-7 lg:grid-cols-[280px_1fr]">
          {data.length > 0 && <ul className="flex gap-2 overflow-x-auto pb-2 lg:flex-col lg:overflow-visible">{data.map((c) => <li key={c.id} className="shrink-0"><button aria-current={id === c.id} onClick={() => setId(c.id)} className="flex w-full items-center gap-3 rounded-xl p-2 pr-4 text-left hover:bg-panel aria-[current=true]:bg-raised">
            <span className="flex size-14 shrink-0 items-center justify-center overflow-hidden rounded-lg bg-card font-title text-xl text-beige">{c.image ? <img src={c.image.thumbUrl} alt="" className="size-full object-cover object-top" /> : c.name[0]?.toUpperCase()}</span><span className="max-w-40 truncate font-medium">{c.name}</span></button></li>)}</ul>}
          <div className={data.length ? "min-w-0" : "col-span-full"}>{id ? <Editor key={id} id={id} refresh={() => mutate()} go={setId} /> : <Empty title={data.length ? t("Pilih watak untuk diubah", "Choose a character to edit") : t("Belum ada watak", "No characters yet")} action={!data.length && <Button look="primary" onClick={() => setId("new")}>{t("Cipta watak pertama", "Create the first character")}</Button>}>{!data.length && t("Watak boleh digunakan semula dalam semua projek anda.", "Characters can be reused in all your projects.")}</Empty>}</div>
        </div>
      )}
    </>
  );
}

function Editor({ id, refresh, go }: { id: string; refresh: () => void; go: (id: string | null) => void }) {
  const t = useT(); const pick = usePick(); const { run, busy, confirm } = useAction(); const isNew = id === "new";
  const { data, mutate } = useSWR<{ character: Character; images: AssetView[] }>(isNew ? null : `/api/characters/${id}`, api);
  const [form, setForm] = useState<Form | null>(isNew ? BLANK : null); const [error, setError] = useState<string | null>(null); const [jobId, setJobId] = useState<string | null>(null);
  const jobs = useJobs(jobId ? `ids=${jobId}` : null, () => { mutate(); refresh(); });
  useEffect(() => { if (data && !form) setForm(toForm(data.character)); }, [data, form]);
  if (!form) return <Loading />;
  const set = (k: keyof Form) => (v: string) => { setForm({ ...form, [k]: v }); if (k === "name" && v.trim()) setError(null); };
  const dirty = isNew || (data && JSON.stringify(form) !== JSON.stringify(toForm(data.character)));
  const save = async () => {
    const saved = await api<Character>(isNew ? "/api/characters" : `/api/characters/${id}`, isNew ? "POST" : "PATCH", form);
    refresh(); if (isNew) go(saved.id); else await mutate();
    return saved;
  };
  return (
    <div className="space-y-6">
      <Panel><form onSubmit={(e) => { e.preventDefault(); if (!form.name.trim()) return setError(t("Beri watak ini satu nama.", "Give this character a name.")); run("save", save, t("Watak disimpan", "Character saved")); }}>
        <div className="grid gap-4 sm:grid-cols-2">
          <TextField label={t("Nama", "Name")} value={form.name} onChange={set("name")} error={error} maxLength={120} /><TextField label={t("Umur", "Age")} value={form.age} onChange={set("age")} maxLength={120} placeholder={t("Contoh: awal 60-an", "Example: early 60s")} />
          <div className="sm:col-span-2"><TextArea label={t("Huraian", "Description")} rows={2} value={form.description} onChange={set("description")} maxLength={1000} /></div>
          <TextArea label={t("Wajah", "Face")} rows={2} value={form.face} onChange={set("face")} maxLength={600} /><TextArea label={t("Rambut", "Hair")} rows={2} value={form.hair} onChange={set("hair")} maxLength={600} />
          <TextArea label={t("Pakaian", "Clothing")} rows={2} value={form.clothing} onChange={set("clothing")} maxLength={600} /><TextArea label={t("Aksesori", "Accessories")} rows={2} value={form.accessories} onChange={set("accessories")} maxLength={600} />
          <TextArea label={t("Personaliti", "Personality")} rows={2} value={form.personality} onChange={set("personality")} maxLength={600} /><OptionSelect label={t("Gaya visual", "Visual style")} options={STYLES} value={form.style} onChange={set("style")} />
        </div>
        <div className="mt-5 flex flex-wrap gap-2"><Button type="submit" look="primary" busy={busy === "save"} disabled={!dirty}>{t("Simpan watak", "Save character")}</Button>
          {!isNew && <><Button look="ghost" icon={<Copy size={16} />} busy={busy === "copy"} onClick={() => run("copy", async () => { const c = await api<Character>(`/api/characters/${id}/duplicate`, "POST", {}); refresh(); go(c.id); }, t("Salinan dibuat", "Copy made"))}>{t("Salin", "Duplicate")}</Button>
            <Button look="danger" icon={<Trash2 size={16} />} onClick={async () => { if (await confirm({ title: t(`Padam ${form.name}?`, `Delete ${form.name}?`), body: t("Watak ini akan dibuang daripada semua babak. Gambarnya kekal dalam galeri.", "This character will be removed from every scene. The images stay in your gallery."), action: t("Padam watak", "Delete character") })) run("d", async () => { await api(`/api/characters/${id}`, "DELETE"); refresh(); go(null); }, t("Watak dipadam", "Character deleted")); }}>{t("Padam", "Delete")}</Button></>}</div>
      </form></Panel>
      {!isNew && <Panel>
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3"><h2 className="text-lg">{t("Gambar rujukan", "Reference images")}</h2><div className="flex flex-wrap gap-2">
          <UploadButton meta={{ characterId: id }} multiple onDone={async (a) => { if (!data?.character.cover_asset_id) await api(`/api/characters/${id}/cover`, "PUT", { assetId: a[0].id }); mutate(); refresh(); }} />
          <Button look="primary" icon={<Sparkles size={16} />} busy={busy === "sheet"} onClick={() => run("sheet", async () => {
            if (dirty) await save();
            const cover = data?.character.cover_asset_id;
            const { jobId } = await generate({ characterId: id, ratio: "4:5", referenceIds: cover ? [cover] : [],
              prompt: `Character reference portrait, front view, full upper body, neutral background, even light. ${characterSheet(form)}.${cover ? " Match the face, hair and clothing in the reference image exactly." : ""} Style: ${phrase(STYLES, form.style)}.` });
            setJobId(jobId);
          })}>{t("Jana potret", "Generate portrait")}</Button></div></div>
        {jobs.data?.filter((j) => j.status !== "succeeded").map((j) => <div key={j.id} className="mb-4 max-w-md"><JobCard job={j} refresh={() => jobs.mutate()} /></div>)}
        {data?.images.length ? <ul className="flex flex-wrap gap-3">{data.images.map((a) => { const main = a.id === data.character.cover_asset_id; return <li key={a.id} className="w-36"><div className={main ? "frame p-1.5" : "p-1.5"}><img src={a.thumbUrl} alt={a.title} className="aspect-4/5 w-full object-cover" /></div>
          {main ? <p className="flex min-h-11 items-center justify-center gap-1.5 text-sm text-beige"><Star size={14} fill="currentColor" />{t("Gambar utama", "Main image")}</p> : <Button look="ghost" className="w-full !px-1" onClick={() => run("cover", async () => { await api(`/api/characters/${id}/cover`, "PUT", { assetId: a.id }); mutate(); refresh(); }, t("Gambar utama ditukar", "Main image changed"))}>{t("Jadikan utama", "Make main")}</Button>}</li>; })}</ul>
          : <p className="text-sm text-mute">{t("Muat naik atau jana satu potret. Gambar utama digunakan sebagai rujukan dalam setiap babak.", "Upload or generate a portrait. The main image is used as the reference in every scene.")}</p>}
      </Panel>}
      {!isNew && <Panel><h2 className="mb-2 text-lg">{t("Prompt konsistensi", "Consistency prompt")}</h2><p className="text-sm text-mute">{characterSheet(form)}. {pick(STYLES.find((s) => s.id === form.style)!.label)}.</p><Button className="mt-3" icon={<Copy size={16} />} onClick={() => run("c", () => navigator.clipboard.writeText(characterSheet(form)), t("Prompt disalin", "Prompt copied"))}>{t("Salin prompt", "Copy prompt")}</Button></Panel>}
    </div>
  );
}
