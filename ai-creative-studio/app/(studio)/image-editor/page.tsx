"use client";
import { Check, Download, FlipHorizontal2, FlipVertical2, FolderOpen, RotateCcw, RotateCw, Wand2 } from "lucide-react";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useRef, useState } from "react";
import useSWR from "swr";
import { useT } from "@/components/i18n";
import { download, generate, JobCard, useJobs } from "@/components/jobs";
import { GalleryPicker, UploadButton } from "@/components/media";
import { Button, Choices, Empty, ErrorNote, IconButton, Loading, OptionSelect, PageHeader, Panel, RatioPicker, SelectField, TextArea, TextField, useAction } from "@/components/ui";
import { api, type AssetView, type Candidate } from "@/lib/client";
import { LIGHTS, phrase, STYLES } from "@/lib/prompt/options";

export default function Page() { return <Suspense fallback={<Loading />}><Editor /></Suspense>; }

function Editor() {
  const t = useT(); const router = useRouter(); const id = useSearchParams().get("asset"); const [picking, setPicking] = useState(false);
  const go = (assetId: string) => router.replace(`/image-editor?asset=${assetId}`);
  return (
    <>
      <PageHeader title={t("Editor gambar", "Image editor")} intro={t("Setiap perubahan disimpan sebagai versi baharu. Gambar asal tidak disentuh.", "Every change is saved as a new version. The original is never touched.")}>
        <Button icon={<FolderOpen size={17} />} onClick={() => setPicking(true)}>{t("Pilih dari galeri", "Choose from gallery")}</Button><UploadButton onDone={(a) => go(a[0].id)} look={id ? "soft" : "primary"} /></PageHeader>
      {id ? <Workspace key={id} id={id} go={go} /> : <Empty title={t("Buka satu gambar untuk mula", "Open an image to start")} action={<Button look="primary" onClick={() => setPicking(true)}>{t("Pilih dari galeri", "Choose from gallery")}</Button>} />}
      <GalleryPicker open={picking} onClose={() => setPicking(false)} onPick={(a) => go(a.id)} />
    </>
  );
}

type Box = { x: number; y: number; width: number; height: number };
function Workspace({ id, go }: { id: string; go: (id: string) => void }) {
  const t = useT(); const { run, busy, toast } = useAction();
  const { data, error, mutate } = useSWR<{ asset: AssetView; versions: AssetView[] }>(`/api/media/${id}`, api);
  const { data: models } = useSWR<Candidate[]>("/api/providers", api);
  const [tab, setTab] = useState("ai"); const [task, setTask] = useState("free"); const [text, setText] = useState(""); const [modelRef, setModelRef] = useState(""); const [light, setLight] = useState("golden"); const [style, setStyle] = useState("watercolor");
  const [cropRatio, setCropRatio] = useState(""); const [box, setBox] = useState<Box | null>(null); const [width, setWidth] = useState(""); const [compare, setCompare] = useState(false);
  const [jobId, setJobId] = useState<string | null>(null);
  const jobs = useJobs(jobId ? `ids=${jobId}` : null, (j) => { if (j.images[0]) { toast(t("Versi baharu siap", "New version ready")); go(j.images[0].id); } });
  if (error) return <ErrorNote error={error} retry={() => mutate()} />;
  if (!data) return <Loading />;
  const { asset, versions } = data; const original = versions[0];
  const editors = models?.filter((m) => m.tasks.includes("image_to_image")) ?? [];
  const keep = "Keep everything else in the image exactly as it is: the subject, composition, framing and details.";
  const tasks: Record<string, { label: string; field?: string; build: () => string }> = {
    free: { label: t("Arahan bebas", "Free instruction"), field: t("Apa yang perlu diubah?", "What should change?"), build: () => `${text} ${keep}` },
    remove: { label: t("Buang latar", "Remove background"), build: () => `Remove the background completely and replace it with a clean, plain white background. ${keep}` },
    background: { label: t("Tukar latar", "Change background"), field: t("Latar baharu", "New background"), build: () => `Replace only the background with: ${text}. Match the light and perspective on the subject. ${keep}` },
    light: { label: t("Pencahayaan", "Lighting"), build: () => `Change only the lighting to ${phrase(LIGHTS, light)}. ${keep}` },
    style: { label: t("Gaya", "Style"), build: () => `Redraw this image in this style: ${phrase(STYLES, style)}. Keep the same subject, pose, composition and framing.` },
    object: { label: t("Ganti objek", "Replace object"), field: t("Contoh: tukar topi merah kepada songkok hitam", "Example: change the red hat to a black songkok"), build: () => `Change this object: ${text}. ${keep}` },
  };
  const active = tasks[task];
  const transform = (body: object) => run("transform", async () => { const a = await api<AssetView>(`/api/media/${id}/transform`, "POST", body); go(a.id); }, t("Versi baharu disimpan", "New version saved"));
  const pickRatio = (r: string) => {
    setCropRatio(r);
    if (!r) return setBox(null);
    const [w, h] = r.split(":").map(Number); const rel = (w / h) / (asset.width / asset.height);
    const width = Math.min(1, rel), height = Math.min(1, 1 / rel);
    setBox({ width, height, x: (1 - width) / 2, y: (1 - height) / 2 });
  };
  const target = Number(width);
  return (
    <div className="grid gap-6 lg:grid-cols-[1fr_360px]">
      <div className="min-w-0 space-y-4">
        <div className="flex min-h-64 items-center justify-center">
          {compare && original.id !== asset.id ? <Compare before={original} after={asset} /> : <div className="frame relative inline-block max-w-full">
            <img src={asset.url} alt={asset.title} width={asset.width} height={asset.height} className="block max-h-[68dvh] w-auto max-w-full" />
            {tab === "adjust" && box && <CropBox box={box} onChange={setBox} />}</div>}
        </div>
        <div className="flex flex-wrap items-center justify-center gap-2 text-sm text-mute"><span>{asset.width} × {asset.height}, {t("versi", "version")} {asset.version}</span>
          {original.id !== asset.id && <Button aria-pressed={compare} onClick={() => setCompare(!compare)}>{compare ? t("Tutup perbandingan", "Close comparison") : t("Banding dengan asal", "Compare with original")}</Button>}
          <Button icon={<Download size={16} />} onClick={() => download(asset.id)}>{t("Muat turun", "Download")}</Button></div>
        {jobs.data?.filter((j) => j.status !== "succeeded").map((j) => <JobCard key={j.id} job={j} refresh={() => jobs.mutate()} />)}
        {versions.length > 1 && <section><h2 className="mb-3 text-lg">{t("Versi", "Versions")}</h2><ol className="flex gap-3 overflow-x-auto pb-2">{versions.map((v) => <li key={v.id} className="shrink-0"><button onClick={() => go(v.id)} aria-current={v.id === id} className="block rounded-lg p-1.5 text-sm text-mute aria-[current=true]:bg-raised aria-[current=true]:text-cream"><img src={v.thumbUrl} alt="" className="h-28 w-auto" /><span className="mt-1.5 block">{v.version === 1 ? t("Asal", "Original") : `${t("Versi", "Version")} ${v.version}`}</span></button></li>)}</ol></section>}
      </div>
      <Panel className="space-y-5 self-start">
        <Choices label={t("Alat", "Tool")} value={tab} onChange={(v) => { setTab(v); setCompare(false); }} options={[{ id: "ai", label: t("Edit dengan AI", "Edit with AI") }, { id: "adjust", label: t("Potong dan putar", "Crop and rotate") }]} />
        {tab === "ai" ? <>
          <Choices label={t("Perubahan", "Change")} value={task} onChange={setTask} options={Object.entries(tasks).map(([k, v]) => ({ id: k, label: v.label }))} />
          {active.field && <TextArea label={task === "object" ? t("Objek dan penggantinya", "The object and its replacement") : active.field} placeholder={task === "object" ? active.field : undefined} value={text} onChange={setText} maxLength={4000} />}
          {task === "light" && <OptionSelect label={t("Pencahayaan", "Lighting")} options={LIGHTS} value={light} onChange={setLight} />}
          {task === "style" && <OptionSelect label={t("Gaya", "Style")} options={STYLES} value={style} onChange={setStyle} />}
          <SelectField label={t("Penyedia dan model", "Provider and model")} value={modelRef} onChange={setModelRef}><option value="">{t("Pilih automatik", "Auto select")}</option>{editors.map((m) => <option key={m.modelRef} value={m.modelRef}>{m.providerName}: {m.modelId}</option>)}</SelectField>
          {models && !editors.length && <p className="text-sm text-warn">{t("Tiada model yang boleh mengedit gambar disambungkan lagi.", "No model that can edit images is connected yet.")}</p>}
          <Button look="primary" className="w-full" icon={<Wand2 size={17} />} busy={busy === "ai"} disabled={!editors.length || (!!active.field && !text.trim())} onClick={() => run("ai", async () => setJobId((await generate({ prompt: active.build(), modelRef: modelRef || null, sourceId: id, projectId: asset.project_id })).jobId))}>{t("Edit gambar", "Edit image")}</Button>
        </> : <>
          <div><p className="mb-1.5 text-sm font-medium">{t("Putar dan balikkan", "Rotate and flip")}</p><div className="flex gap-1">
            <IconButton disabled={!!busy} label={t("Putar ke kiri", "Rotate left")} onClick={() => transform({ rotate: 270 })}><RotateCcw size={19} /></IconButton><IconButton disabled={!!busy} label={t("Putar ke kanan", "Rotate right")} onClick={() => transform({ rotate: 90 })}><RotateCw size={19} /></IconButton>
            <IconButton disabled={!!busy} label={t("Balikkan mendatar", "Flip horizontally")} onClick={() => transform({ flipX: true })}><FlipHorizontal2 size={19} /></IconButton><IconButton disabled={!!busy} label={t("Balikkan menegak", "Flip vertically")} onClick={() => transform({ flipY: true })}><FlipVertical2 size={19} /></IconButton></div></div>
          <div className="space-y-3 border-t border-line pt-4"><RatioPicker value={cropRatio} onChange={pickRatio} auto={t("Tiada", "None")} />
            {box && <><p className="text-[13px] text-mute">{t("Seret kotak pada gambar, atau guna anak panah. Seret penjuru untuk ubah saiz.", "Drag the box on the image, or use the arrow keys. Drag the corner to resize.")}</p><Button look="primary" icon={<Check size={17} />} busy={busy === "transform"} onClick={() => transform({ crop: box })}>{t("Potong gambar", "Crop image")}</Button></>}</div>
          <div className="flex items-end gap-2 border-t border-line pt-4"><div className="flex-1"><TextField label={t("Lebar baharu (px)", "New width (px)")} type="number" min={16} max={8192} value={width} onChange={setWidth} placeholder={String(asset.width)} hint={target >= 16 ? `${target} × ${Math.round(target * asset.height / asset.width)}` : t("Tinggi ikut nisbah asal.", "Height follows the original ratio.")} /></div>
            <Button className="mb-6" disabled={!(target >= 16 && target <= 8192)} busy={busy === "transform"} onClick={() => transform({ width: Math.round(target) })}>{t("Ubah saiz", "Resize")}</Button></div>
        </>}
      </Panel>
    </div>
  );
}

const clamp = (v: number, max: number) => Math.min(Math.max(v, 0), Math.max(max, 0));
/** Keeps its ratio. Moves by dragging or arrow keys; the corner handle (or +/-) changes its size. */
function CropBox({ box, onChange }: { box: Box; onChange: (b: Box) => void }) {
  const t = useT(); const ref = useRef<HTMLDivElement>(null); const drag = useRef<{ x: number; y: number; box: Box; size: boolean } | null>(null);
  const move = (b: Box, dx: number, dy: number) => onChange({ ...b, x: clamp(b.x + dx, 1 - b.width), y: clamp(b.y + dy, 1 - b.height) });
  const scale = (b: Box, by: number) => { const s = Math.max(0.12 / Math.min(b.width, b.height), Math.min(by, (1 - b.x) / b.width, (1 - b.y) / b.height)); onChange({ ...b, width: Math.min(1, b.width * s), height: Math.min(1, b.height * s) }); };
  const start = (size: boolean) => (e: React.PointerEvent) => { e.preventDefault(); e.stopPropagation(); ref.current!.setPointerCapture(e.pointerId); ref.current!.focus(); drag.current = { x: e.clientX, y: e.clientY, box, size }; };
  return (
    <div className="absolute inset-0 overflow-hidden">
      <div ref={ref} tabIndex={0} role="group" aria-label={t("Kotak potong", "Crop box")} className="absolute cursor-move touch-none border border-cream shadow-[0_0_0_9999px_rgb(20_18_17/0.65)]"
        style={{ left: `${box.x * 100}%`, top: `${box.y * 100}%`, width: `${box.width * 100}%`, height: `${box.height * 100}%` }} onPointerDown={start(false)}
        onPointerMove={(e) => { const d = drag.current; if (!d) return; const r = ref.current!.parentElement!.getBoundingClientRect(); const dx = (e.clientX - d.x) / r.width, dy = (e.clientY - d.y) / r.height; if (d.size) scale(d.box, 1 + Math.max(dx / d.box.width, dy / d.box.height)); else move(d.box, dx, dy); }}
        onPointerUp={() => { drag.current = null; }} onPointerCancel={() => { drag.current = null; }}
        onKeyDown={(e) => { const step = ({ ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] } as Record<string, number[]>)[e.key]; if (step) { e.preventDefault(); move(box, step[0] / 50, step[1] / 50); } if (e.key === "+" || e.key === "=") scale(box, 1.05); if (e.key === "-") scale(box, 0.95); }}>
        <span onPointerDown={start(true)} className="absolute bottom-0 right-0 flex size-11 cursor-nwse-resize touch-none items-end justify-end"><span className="size-4 bg-cream" /></span>
      </div>
    </div>
  );
}
function Compare({ before, after }: { before: AssetView; after: AssetView }) {
  const t = useT(); const [at, setAt] = useState(50);
  return (
    <div className="w-full max-w-3xl"><div className="relative mx-auto max-h-[68dvh] max-w-full overflow-hidden" style={{ aspectRatio: after.width / after.height }}>
      <img src={after.url} alt={t("Selepas", "After")} className="size-full object-contain" /><img src={before.url} alt={t("Sebelum", "Before")} className="absolute -inset-px size-[calc(100%+2px)] max-w-none bg-ink object-contain" style={{ clipPath: `inset(0 ${100 - at}% 0 0)` }} />
      <span className="absolute inset-y-0 w-0.5 bg-cream" style={{ left: `${at}%` }} /></div>
      <label className="mt-3 flex items-center gap-3 text-sm text-mute">{t("Sebelum", "Before")}<input type="range" min={0} max={100} value={at} onChange={(e) => setAt(Number(e.target.value))} aria-label={t("Kedudukan perbandingan", "Comparison position")} className="h-11 flex-1 accent-[var(--color-beige)]" />{t("Selepas", "After")}</label></div>
  );
}
