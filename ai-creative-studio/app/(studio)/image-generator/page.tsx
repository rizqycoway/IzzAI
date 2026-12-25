"use client";
import { Clapperboard, PencilRuler, Sparkles, Undo2, Wand2 } from "lucide-react";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import useSWR from "swr";
import { AssetDialog } from "@/components/asset-dialog";
import { useLocale, usePick, useT } from "@/components/i18n";
import { generate, JobCard, useJobs, type GenerateBody } from "@/components/jobs";
import { ReferencePicker } from "@/components/media";
import { SendToScene } from "@/components/send-to-scene";
import { Button, Choices, Empty, Panel, RatioPicker, SelectField, TextArea, useAction } from "@/components/ui";
import { api, handoff, type AssetView, type Candidate, type Character, type JobView, type Profile, type Project } from "@/lib/client";
import { QUALITIES } from "@/lib/prompt/options";

export default function Generator() {
  const t = useT(); const pick = usePick(); const locale = useLocale(); const router = useRouter(); const { run, busy, toast } = useAction();
  const { data: me } = useSWR<Profile>("/api/me", api);
  const { data: models } = useSWR<Candidate[]>("/api/providers", api);
  const { data: projects } = useSWR<Project[]>("/api/projects", api);
  const { data: characters } = useSWR<Character[]>("/api/characters", api);
  const [prompt, setPrompt] = useState(""); const [before, setBefore] = useState<string | null>(null);
  const [negative, setNegative] = useState(""); const [modelRef, setModelRef] = useState(""); const [ratio, setRatio] = useState("9:16"); const [quality, setQuality] = useState("standard");
  const [count, setCount] = useState("1"); const [refs, setRefs] = useState<AssetView[]>([]); const [cast, setCast] = useState<string[]>([]); const [projectId, setProjectId] = useState("");
  const [open, setOpen] = useState<AssetView | null>(null); const [toScene, setToScene] = useState<AssetView | null>(null); const [error, setError] = useState<string | null>(null);
  const { data: jobs, mutate } = useJobs("", (j) => j.status === "succeeded" && toast(t("Gambar siap", "Image ready")));
  const loaded = useRef(false);
  const [bodies] = useState(() => new Map<string, GenerateBody>());

  useEffect(() => {
    if (!me || loaded.current) return;
    loaded.current = true;
    const from = handoff.take<{ prompt?: string; negative?: string; ratio?: string; refs?: AssetView[] }>("generator");
    setRatio(from?.ratio ?? me.default_ratio); setQuality(me.default_quality);
    if (from?.prompt) setPrompt(from.prompt);
    if (from?.negative) setNegative(from.negative);
    if (from?.refs) setRefs(from.refs);
  }, [me]);

  const images = models?.filter((m) => m.tasks.includes("text_to_image")) ?? [];
  const model = images.find((m) => m.modelRef === modelRef);
  const maxRefs = Math.min(8, model ? model.maxReferences : Math.max(0, ...images.map((m) => m.maxReferences)));
  const maxCount = Math.min(4, model ? model.maxOutputs : 4);

  const send = (body: GenerateBody) => run("generate", async () => { const { jobId } = await generate(body); bodies.set(jobId, body); await mutate(); });
  const submit = () => {
    if (!prompt.trim()) { setError(t("Tulis apa yang anda mahu lihat dalam gambar.", "Describe what you want to see in the picture.")); return; }
    setError(null);
    send({ prompt, negativePrompt: negative, modelRef: modelRef || null, ratio, quality, count: Math.min(Number(count), maxCount), referenceIds: refs.slice(0, maxRefs).map((r) => r.id), characterIds: cast, projectId: projectId || null });
  };
  // A job from an earlier visit has no stored settings, so rebuild the parts that are known.
  const retry = (j: JobView) => send(bodies.get(j.id) ?? { prompt: j.prompt, ratio: j.ratio, count: j.count, quality, projectId: j.projectId, sceneId: j.sceneId });

  return (
    <div className="grid gap-6 lg:grid-cols-[380px_1fr]">
      <form className="space-y-5 lg:sticky lg:top-20 lg:max-h-[calc(100dvh-6rem)] lg:self-start lg:overflow-y-auto lg:pr-2" onSubmit={(e) => { e.preventDefault(); submit(); }}>
        <h1 className="text-3xl">{t("Penjana gambar", "Image generator")}</h1>
        <div>
          <TextArea label="Prompt" rows={6} value={prompt} error={error} onChange={(v) => { setPrompt(v); if (v.trim()) setError(null); }} maxLength={8000} placeholder={t("Contoh: Nelayan tua membaiki pukat di jeti kayu waktu subuh", "Example: An old fisherman mending nets on a wooden jetty at dawn")} />
          <div className="mt-2 flex gap-2">
            <Button look="ghost" icon={<Wand2 size={16} />} busy={busy === "enhance"} disabled={!prompt.trim()} onClick={() => run("enhance", async () => {
              const r = await api<{ prompt: string; negative_prompt: string }>("/api/assist", "POST", { action: "enhance", idea: prompt, style: me?.default_style, ratio, language: locale });
              setBefore(prompt); setPrompt(r.prompt); if (!negative) setNegative(r.negative_prompt);
            })}>{t("Perkaya prompt", "Enhance prompt")}</Button>
            {before !== null && <Button look="ghost" icon={<Undo2 size={16} />} onClick={() => { setPrompt(before); setBefore(null); }}>{t("Pulihkan asal", "Restore original")}</Button>}
          </div>
        </div>
        <SelectField label={t("Penyedia dan model", "Provider and model")} value={modelRef} onChange={setModelRef} hint={modelRef ? undefined : t("Studio memilih penyedia bersambung yang menyokong tetapan anda.", "The studio picks a connected provider that supports your settings.")}>
          <option value="">{t("Pilih automatik", "Auto select")}</option>
          {[...new Set(images.map((m) => m.providerName))].map((p) => <optgroup key={p} label={p}>{images.filter((m) => m.providerName === p).map((m) => <option key={m.modelRef} value={m.modelRef}>{m.modelId}{m.price ? ` (${m.price.amount} ${m.price.currency})` : ""}</option>)}</optgroup>)}
        </SelectField>
        <RatioPicker value={ratio} onChange={setRatio} allowed={model?.ratios} />
        <Choices label={t("Kualiti", "Quality")} value={quality} onChange={setQuality} options={QUALITIES.map((q) => ({ id: q.id, label: pick(q.label), disabled: !!model?.qualities.length && !model.qualities.includes(q.id) }))} />
        <Choices label={t("Bilangan gambar", "Number of images")} value={String(Math.min(Number(count), maxCount))} onChange={setCount} options={[1, 2, 3, 4].map((n) => ({ id: String(n), label: n, disabled: n > maxCount }))} />
        <ReferencePicker value={refs} onChange={setRefs} max={maxRefs} />
        {!!characters?.length && (
          <fieldset><legend className="mb-1.5 text-sm font-medium">{t("Watak", "Characters")}</legend><div className="flex flex-wrap gap-2">
            {characters.map((c) => <label key={c.id} className="flex min-h-11 cursor-pointer items-center gap-2 rounded-lg border border-line px-3 text-sm text-mute has-checked:border-beige has-checked:bg-raised has-checked:text-cream has-focus-visible:outline-2 has-focus-visible:outline-beige"><input type="checkbox" className="sr-only" checked={cast.includes(c.id)} onChange={() => setCast(cast.includes(c.id) ? cast.filter((x) => x !== c.id) : [...cast, c.id].slice(0, 6))} />{c.image && <img src={c.image.thumbUrl} alt="" className="size-7 rounded-full object-cover" />}{c.name}</label>)}
          </div></fieldset>
        )}
        <details className="rounded-xl bg-panel px-4 py-3"><summary className="text-sm font-medium">{t("Pilihan lain", "More options")}</summary><div className="mt-4 space-y-4">
          <TextArea label={t("Prompt negatif", "Negative prompt")} rows={2} value={negative} onChange={setNegative} maxLength={2000} hint={model && !model.negativePrompt ? t("Model ini tiada medan khas, jadi ia ditambah pada prompt sebagai perkara yang perlu dielakkan.", "This model has no separate field, so it's added to the prompt as things to avoid.") : t("Perkara yang tidak patut muncul.", "What shouldn't appear.")} />
          <SelectField label={t("Simpan ke projek", "Save to project")} value={projectId} onChange={setProjectId}><option value="">{t("Tiada projek", "No project")}</option>{projects?.map((p) => <option key={p.id} value={p.id}>{p.title}</option>)}</SelectField>
        </div></details>
        <div className="sticky bottom-0 z-10 bg-ink py-3"><Button type="submit" look="primary" className="w-full" busy={busy === "generate"} icon={<Sparkles size={17} />}>{t("Jana gambar", "Generate image")}</Button></div>
      </form>
      <section aria-label={t("Hasil", "Results")} className="min-w-0 space-y-4">
        {jobs?.map((j) => <JobCard key={j.id} job={j} refresh={() => mutate()} onOpen={setOpen} onRetry={() => retry(j)} actions={(a) => <>
          <Button icon={<PencilRuler size={16} />} onClick={() => router.push(`/image-editor?asset=${a.id}`)}>{t("Edit", "Edit")}</Button>
          <Button icon={<Clapperboard size={16} />} onClick={() => setToScene(a)}>{t("Hantar ke babak", "Send to scene")}</Button>
          <Button look="ghost" onClick={() => retry(j)}>{t("Jana semula", "Generate again")}</Button></>} />)}
        {jobs && !jobs.length && <Empty title={t("Gambar anda akan muncul di sini", "Your images will appear here")}>{t("Tulis prompt, pilih nisbah, kemudian jana. Setiap hasil turut disimpan dalam galeri.", "Write a prompt, choose a ratio, then generate. Every result is also saved to your gallery.")}</Empty>}
        {!jobs && <Panel className="develop h-72" />}
      </section>
      <AssetDialog asset={open} onClose={() => { setOpen(null); mutate(); }} />
      <SendToScene asset={toScene} onClose={() => setToScene(null)} />
    </div>
  );
}
