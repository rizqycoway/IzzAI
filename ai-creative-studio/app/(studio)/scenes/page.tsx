"use client";
import { ArrowLeft, ArrowRight, Copy, ImageUp, Plus, Sparkles, Trash2 } from "lucide-react";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useMemo, useRef, useState } from "react";
import useSWR from "swr";
import { usePick, useT } from "@/components/i18n";
import { generate, isRunning, JobCard, ratioStyle, useJobs } from "@/components/jobs";
import { GalleryPicker, ReferencePicker } from "@/components/media";
import { Button, Empty, ErrorNote, LinkButton, Loading, OptionSelect, PageHeader, Panel, SelectField, TextArea, TextField, useAction } from "@/components/ui";
import { api, ApiError, type AssetView, type Candidate, type Character, type Project, type Scene } from "@/lib/client";
import { CAMERAS, LIGHTS } from "@/lib/prompt/options";

export default function Page() { return <Suspense fallback={<Loading />}><Builder /></Suspense>; }
type Data = { project: Project; scenes: Scene[]; assets: AssetView[] };
type Save = "saved" | "saving" | "failed";

function Builder() {
  const t = useT(); const router = useRouter(); const query = useSearchParams(); const { run, busy, confirm } = useAction();
  const { data: projects, error: listError } = useSWR<Project[]>("/api/projects", api);
  const id = query.get("project") ?? projects?.[0]?.id ?? null;
  const { data, error, mutate } = useSWR<Data>(id ? `/api/projects/${id}` : null, api);
  const jobs = useJobs(id ? `project=${id}` : null, () => mutate());
  const [sel, setSel] = useState<string | null>(null);
  // Set by the open scene, so its unsaved text is written before anything that reads it.
  const flush = useRef<() => Promise<void>>(async () => {});
  if (listError || error) return <ErrorNote error={listError ?? error} retry={() => mutate()} />;
  if (projects && !id) return <><PageHeader title={t("Pembina babak", "Scene builder")} /><Empty title={t("Mulakan dengan satu projek", "Start with a project")} action={<><LinkButton look="primary" href="/projects/new">{t("Cipta projek", "Create project")}</LinkButton><LinkButton href="/prompt-builder">{t("Biar AI tulis cerita", "Let AI write the story")}</LinkButton></>} /></>;
  if (!data) return <Loading />;
  const { project, scenes } = data; const scene = scenes.find((s) => s.id === sel) ?? scenes[0]; const at = scenes.indexOf(scene);
  const jobOf = (sid: string) => jobs.data?.find((j) => j.sceneId === sid);
  const refresh = () => mutate();
  const add = () => run("add", async () => { await flush.current(); const { ids } = await api(`/api/projects/${id}/scenes`, "POST", { scenes: [{}] }); await refresh(); setSel(ids[0]); });
  const move = (by: number) => run("move", async () => { await flush.current(); const ids = scenes.map((s) => s.id); [ids[at], ids[at + by]] = [ids[at + by], ids[at]]; await api(`/api/projects/${id}/scenes`, "PUT", { ids }); await refresh(); });
  const missing = scenes.filter((s) => !s.image && (s.image_prompt || s.description).trim() && !(jobOf(s.id) && isRunning(jobOf(s.id)!)));
  return (
    <>
      <PageHeader title={project.title} intro={`${scenes.length} ${t("babak", "scenes")}, ${project.ratio}`}>
        <div className="w-56"><SelectField label={t("Projek", "Project")} value={project.id} onChange={async (v) => { await flush.current().catch(() => {}); setSel(null); router.replace(`/scenes?project=${v}`); }}>{projects?.map((p) => <option key={p.id} value={p.id}>{p.title}</option>)}</SelectField></div>
        <LinkButton className="self-end" href={`/projects/${project.id}`}>{t("Butiran dan eksport", "Details and export")}</LinkButton>
      </PageHeader>
      {!scenes.length ? <Empty title={t("Papan cerita masih kosong", "The storyboard is still empty")} action={<Button look="primary" busy={busy === "add"} icon={<Plus size={17} />} onClick={add}>{t("Tambah babak pertama", "Add the first scene")}</Button>} /> : <>
        <ol className="-mx-4 flex gap-3 overflow-x-auto px-4 pb-4 sm:mx-0 sm:px-0" aria-label={t("Papan cerita", "Storyboard")}>
          {scenes.map((s, i) => { const j = jobOf(s.id); const running = !!j && isRunning(j); return (
            <li key={s.id} className="shrink-0"><button aria-current={s.id === scene.id} onClick={() => { flush.current().catch(() => {}); setSel(s.id); }} className="block rounded-xl p-2 text-left text-sm text-mute hover:text-cream aria-[current=true]:bg-raised aria-[current=true]:text-cream">
              <span className={`frame flex h-36 items-center justify-center overflow-hidden ${running ? "develop" : "bg-panel"}`} style={ratioStyle(project.ratio)}>{s.image && !running ? <img src={s.image.thumbUrl} alt="" className="size-full object-cover" /> : <span className="font-title text-2xl">{i + 1}</span>}</span>
              <span className="mt-1.5 block w-0 min-w-full truncate">{i + 1}. {s.title || t("Tanpa tajuk", "Untitled")}</span>{j && (j.status === "failed" || j.status === "awaiting_approval") && <span className="block text-[13px] text-bad">{j.status === "failed" ? t("Gagal", "Failed") : t("Perlu keputusan", "Needs decision")}</span>}</button></li>); })}
          <li className="shrink-0 p-2"><button onClick={add} disabled={!!busy} className="frame flex h-36 flex-col items-center justify-center gap-1 text-sm text-mute hover:text-cream" style={ratioStyle(project.ratio)}><Plus size={20} />{t("Babak", "Scene")}</button></li>
        </ol>
        <div className="mb-6 flex flex-wrap gap-2">
          <Button look="ghost" icon={<ArrowLeft size={16} />} disabled={at <= 0 || !!busy} onClick={() => move(-1)}>{t("Alih ke kiri", "Move left")}</Button><Button look="ghost" icon={<ArrowRight size={16} />} disabled={at >= scenes.length - 1 || !!busy} onClick={() => move(1)}>{t("Alih ke kanan", "Move right")}</Button>
          <Button look="ghost" icon={<Copy size={16} />} busy={busy === "copy"} onClick={() => run("copy", async () => { await flush.current(); await api(`/api/scenes/${scene.id}/duplicate`, "POST", {}); await refresh(); }, t("Babak disalin", "Scene duplicated"))}>{t("Salin babak", "Duplicate scene")}</Button>
          <Button look="ghost" icon={<Trash2 size={16} />} onClick={async () => { if (await confirm({ title: t(`Padam babak ${at + 1}?`, `Delete scene ${at + 1}?`), body: t("Teks babak ini akan hilang. Gambarnya kekal dalam galeri.", "This scene's text will be lost. Its image stays in your gallery."), action: t("Padam babak", "Delete scene") })) run("del", async () => { flush.current = async () => {}; await api(`/api/scenes/${scene.id}`, "DELETE"); setSel(null); await refresh(); }, t("Babak dipadam", "Scene deleted")); }}>{t("Padam babak", "Delete scene")}</Button>
          {missing.length > 1 && <Button className="ml-auto" icon={<Sparkles size={16} />} busy={busy === "all"} onClick={async () => { if (await confirm({ title: t(`Jana gambar untuk ${missing.length} babak?`, `Generate images for ${missing.length} scenes?`), body: t("Setiap gambar menggunakan kuota anda dan mungkin dikenakan caj oleh penyedia.", "Each image uses your quota and the provider may charge for it."), action: t("Jana semua", "Generate all") })) run("all", async () => { await flush.current(); try { for (const s of missing) await generate({ sceneId: s.id }); } finally { await jobs.mutate(); } }); }}>{t(`Jana ${missing.length} babak tanpa gambar`, `Generate ${missing.length} scenes without images`)}</Button>}
        </div>
        <SceneEditor key={scene.id} scene={scene} project={project} assets={data.assets} job={jobOf(scene.id)} refreshJobs={() => jobs.mutate()} refresh={refresh} register={(f) => { flush.current = f; }} />
      </>}
    </>
  );
}

const FIELDS = ["title", "description", "background", "image_prompt", "negative_prompt", "camera_angle", "lighting", "narration", "character_ids", "reference_asset_ids"] as const;
type Form = Pick<Scene, (typeof FIELDS)[number]>;

function SceneEditor({ scene, project, assets, job, refresh, refreshJobs, register }: { scene: Scene; project: Project; assets: AssetView[]; job?: import("@/lib/client").JobView; refresh: () => Promise<unknown>; refreshJobs: () => void; register: (f: () => Promise<void>) => void }) {
  const t = useT(); const pick = usePick(); const { run, busy } = useAction();
  const { data: characters } = useSWR<Character[]>("/api/characters", api); const { data: models } = useSWR<Candidate[]>("/api/providers", api);
  const [form, setForm] = useState<Form>(() => Object.fromEntries(FIELDS.map((k) => [k, scene[k]])) as Form);
  const [state, setState] = useState<Save>("saved"); const [failure, setFailure] = useState(""); const [modelRef, setModelRef] = useState(""); const [choosing, setChoosing] = useState(false);
  const pending = useRef<Partial<Form>>({}); const timer = useRef<ReturnType<typeof setTimeout>>(undefined); const chain = useRef<Promise<void>>(Promise.resolve());
  const later = useRef({ refresh, pick }); later.current = { refresh, pick };

  // One save at a time, in order, so an older save can never land on top of a newer one.
  const flush = useCallback(() => {
    clearTimeout(timer.current);
    chain.current = chain.current.catch(() => {}).then(async () => {
      const patch = pending.current;
      if (!Object.keys(patch).length) return;
      pending.current = {}; setState("saving");
      try { await api(`/api/scenes/${scene.id}`, "PATCH", patch); if (!Object.keys(pending.current).length) setState("saved"); later.current.refresh(); }
      catch (e) { pending.current = { ...patch, ...pending.current }; setState("failed"); setFailure(e instanceof ApiError ? later.current.pick(e.text) : ""); throw e; }
    });
    return chain.current;
  }, [scene.id]);
  const mounted = useRef(register); mounted.current = register;
  useEffect(() => { mounted.current(flush); return () => { flush().catch(() => {}); }; }, [flush]);
  useEffect(() => { const warn = (e: BeforeUnloadEvent) => { if (Object.keys(pending.current).length) e.preventDefault(); }; addEventListener("beforeunload", warn); return () => removeEventListener("beforeunload", warn); }, []);
  const set = <K extends keyof Form>(k: K) => (v: Form[K]) => { setForm((f) => ({ ...f, [k]: v })); pending.current = { ...pending.current, [k]: v }; setState("saving"); clearTimeout(timer.current); timer.current = setTimeout(() => flush().catch(() => {}), 800); };

  const [extra, setExtra] = useState<AssetView[]>([]);
  const { data: gallery } = useSWR<{ items: AssetView[] }>(form.reference_asset_ids.some((i) => ![...assets, ...extra].some((a) => a.id === i)) ? "/api/media" : null, api);
  const refs = useMemo(() => form.reference_asset_ids.map((i) => [...extra, ...assets, ...(gallery?.items ?? [])].find((a) => a.id === i)).filter(Boolean) as AssetView[], [form.reference_asset_ids, extra, assets, gallery]);
  const busyJob = !!job && isRunning(job);
  const start = () => run("generate", async () => { await flush(); await generate({ sceneId: scene.id, modelRef: modelRef || null }); refreshJobs(); });
  return (
    <div className="grid gap-6 lg:grid-cols-[1fr_360px]">
      <Panel className="order-2 space-y-5 lg:order-1">
        <div className="flex items-center justify-between gap-3"><h2 className="text-xl">{t("Butiran babak", "Scene details")}</h2><span role="status" className={`text-[13px] ${state === "failed" ? "text-bad" : "text-mute"}`}>{state === "saved" ? t("Disimpan", "Saved") : state === "saving" ? t("Menyimpan", "Saving") : failure || t("Belum disimpan", "Not saved")}</span></div>
        {state === "failed" && <Button onClick={() => flush().catch(() => {})}>{t("Simpan semula", "Save again")}</Button>}
        <TextField label={t("Tajuk babak", "Scene title")} value={form.title} onChange={set("title")} maxLength={160} />
        <TextArea label={t("Apa yang berlaku", "What happens")} value={form.description} onChange={set("description")} maxLength={2000} />
        <TextArea label={t("Prompt gambar", "Image prompt")} rows={4} value={form.image_prompt} onChange={set("image_prompt")} maxLength={6000} hint={t("Gaya projek, latar, kamera, cahaya dan watak ditambah secara automatik.", "The project's style, the setting, camera, light and characters are added automatically.")} />
        <TextArea label={t("Latar", "Setting")} rows={2} value={form.background} onChange={set("background")} maxLength={1000} />
        <div className="grid gap-4 sm:grid-cols-2"><OptionSelect label={t("Sudut kamera", "Camera angle")} blank={t("Bebas", "Any")} options={CAMERAS} value={form.camera_angle} onChange={set("camera_angle")} /><OptionSelect label={t("Pencahayaan", "Lighting")} blank={t("Bebas", "Any")} options={LIGHTS} value={form.lighting} onChange={set("lighting")} /></div>
        <fieldset><legend className="mb-1.5 text-sm font-medium">{t("Watak dalam babak", "Characters in the scene")}</legend>{characters?.length ? <div className="flex flex-wrap gap-2">{characters.map((c) => <label key={c.id} className="flex min-h-11 cursor-pointer items-center gap-2 rounded-lg border border-line px-3 text-sm text-mute has-checked:border-beige has-checked:bg-raised has-checked:text-cream has-focus-visible:outline-2 has-focus-visible:outline-beige"><input type="checkbox" className="sr-only" checked={form.character_ids.includes(c.id)} onChange={() => set("character_ids")(form.character_ids.includes(c.id) ? form.character_ids.filter((x) => x !== c.id) : [...form.character_ids, c.id].slice(0, 6))} />{c.image && <img src={c.image.thumbUrl} alt="" className="size-7 rounded-full object-cover" />}{c.name}</label>)}</div> : <LinkButton href="/characters">{t("Cipta watak", "Create character")}</LinkButton>}</fieldset>
        <ReferencePicker value={refs} max={8} onChange={(v) => { setExtra(v); set("reference_asset_ids")(v.map((a) => a.id)); }} />
        <TextArea label={t("Teks cerita", "Story text")} value={form.narration} onChange={set("narration")} maxLength={2000} hint={t("Teks yang mengiringi gambar ini. Disertakan dalam eksport.", "The text that goes with this picture. Included in the export.")} />
        <TextArea label={t("Prompt negatif", "Negative prompt")} rows={2} value={form.negative_prompt} onChange={set("negative_prompt")} maxLength={2000} />
      </Panel>
      <div className="order-1 space-y-4 lg:order-2">
        {scene.image && !busyJob && <div className="frame mx-auto max-w-sm"><img src={scene.image.url} alt={form.title} width={scene.image.width} height={scene.image.height} className="h-auto w-full" /></div>}
        {job && job.status !== "succeeded" && job.status !== "cancelled" && <JobCard job={job} refresh={refreshJobs} onRetry={start} />}
        {!scene.image && !busyJob && <div className="frame mx-auto flex max-h-96 items-center justify-center bg-panel p-6 text-center text-sm text-mute" style={ratioStyle(project.ratio)}>{t("Gambar babak ini akan muncul di sini.", "This scene's image will appear here.")}</div>}
        <SelectField label={t("Penyedia dan model", "Provider and model")} value={modelRef} onChange={setModelRef}><option value="">{t("Pilih automatik", "Auto select")}</option>{models?.filter((m) => m.tasks.some((x) => x !== "text")).map((m) => <option key={m.modelRef} value={m.modelRef}>{m.providerName}: {m.modelId}</option>)}</SelectField>
        <Button look="primary" className="w-full" icon={<Sparkles size={17} />} disabled={busyJob || !(form.image_prompt || form.description).trim()} busy={busy === "generate"} onClick={start}>{scene.image ? t("Jana semula gambar", "Generate image again") : t("Jana gambar babak", "Generate scene image")}</Button>
        <Button className="w-full" icon={<ImageUp size={17} />} onClick={() => setChoosing(true)}>{t("Guna gambar sedia ada", "Use an existing image")}</Button>
        <GalleryPicker open={choosing} onClose={() => setChoosing(false)} onPick={(a) => run("img", async () => { await api(`/api/scenes/${scene.id}`, "PATCH", { image_asset_id: a.id }); await refresh(); }, t("Gambar babak ditukar", "Scene image changed"))} />
      </div>
    </div>
  );
}
