"use client";
import { BookOpen, Copy, ImagePlus, Lightbulb, Save, Trash2, Type } from "lucide-react";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import useSWR from "swr";
import { useLocale, useT } from "@/components/i18n";
import { Button, Choices, IconButton, OptionSelect, PageHeader, Panel, RatioPicker, SelectField, TextArea, TextField, useAction } from "@/components/ui";
import { api, handoff, type Character, type Profile } from "@/lib/client";
import { composePrompt } from "@/lib/prompt/compose";
import { CAMERAS, CATEGORIES, LIGHTS, STYLES } from "@/lib/prompt/options";
import type { Story } from "@/lib/prompt/assist";

const DRAFT = "draft:prompt-builder";
export default function PromptBuilder() {
  const t = useT(); const locale = useLocale(); const router = useRouter(); const { run, busy } = useAction();
  const { data: me } = useSWR<Profile>("/api/me", api);
  const templates = useSWR<{ id: string; name: string; prompt: string; negative_prompt: string }[]>("/api/templates", api);
  const [mode, setMode] = useState("story");
  const [f, setF] = useState({ idea: "", category: "cinematic", style: "cinematic", ratio: "9:16", sceneCount: "6" });
  const [ideas, setIdeas] = useState<{ title: string; idea: string }[]>([]); const [titles, setTitles] = useState<string[]>([]); const [story, setStory] = useState<Story | null>(null);
  const [m, setM] = useState({ subject: "", background: "", camera: "", lighting: "", negative: "" }); const [edited, setEdited] = useState<string | null>(null); const [name, setName] = useState("");
  const set = (k: keyof typeof f) => (v: string) => setF((x) => ({ ...x, [k]: v }));
  const setPart = (k: keyof typeof m) => (v: string) => { setM((x) => ({ ...x, [k]: v })); if (k !== "negative") setEdited(null); };
  const loaded = useRef(false);

  // A generated story costs money and time, so a reload must not lose it.
  useEffect(() => {
    if (!me || loaded.current) return;
    loaded.current = true;
    const saved = JSON.parse(localStorage.getItem(DRAFT) ?? "null");
    if (saved) { setF(saved.f); setStory(saved.story); } else setF((x) => ({ ...x, ratio: me.default_ratio, style: me.default_style }));
  }, [me]);
  useEffect(() => { if (loaded.current) localStorage.setItem(DRAFT, JSON.stringify({ f, story })); }, [f, story]);

  const ask = <T,>(action: string) => api<T>("/api/assist", "POST", { action, ...f, sceneCount: Number(f.sceneCount), language: locale });
  const composed = edited ?? composePrompt({ ...m, style: f.style });
  const editScene = (i: number, patch: Partial<Story["scenes"][number]>) => setStory((s) => s && { ...s, scenes: s.scenes.map((x, k) => (k === i ? { ...x, ...patch } : x)) });

  const saveStory = () => run("project", async () => {
    const project = await api("/api/projects", "POST", { title: story!.title || t("Cerita tanpa tajuk", "Untitled story"), description: story!.outline, category: f.category, style: f.style, ratio: f.ratio });
    const cast = new Map<string, string>();
    for (const c of story!.characters) if (c.name) cast.set(c.name.toLowerCase(), (await api<Character>("/api/characters", "POST", { ...c, style: f.style })).id);
    await api(`/api/projects/${project.id}/scenes`, "POST", { scenes: story!.scenes.map(({ characters, ...s }) => ({
      ...s, negative_prompt: story!.negative_prompt, character_ids: [...new Set(characters.map((n) => cast.get(n.toLowerCase())).filter(Boolean))].slice(0, 6),
    })) });
    localStorage.removeItem(DRAFT);
    router.push(`/scenes?project=${project.id}`);
  });

  return (
    <>
      <PageHeader title={t("Pembina prompt", "Prompt builder")} intro={t("Mulakan dengan satu idea. AI membantu menulis babak dan prompt, dan anda boleh mengubah setiap baris.", "Start with an idea. AI helps write the scenes and prompts, and you can change every line.")} />
      <div className="mb-6"><Choices label={t("Apa yang anda bina?", "What are you building?")} value={mode} onChange={setMode} options={[{ id: "story", label: t("Cerita berbabak", "A story in scenes") }, { id: "single", label: t("Satu prompt gambar", "One image prompt") }]} /></div>
      <div className="grid gap-6 lg:grid-cols-[400px_1fr]">
        <Panel className="space-y-5 self-start">
          {mode === "story" ? <>
            <TextArea label={t("Idea anda", "Your idea")} rows={5} value={f.idea} onChange={set("idea")} maxLength={8000} placeholder={t("Contoh: Seorang budak menemui peta lama di loteng rumah nenek", "Example: A child finds an old map in grandmother's attic")} />
            <div className="flex flex-wrap gap-2">
              <Button busy={busy === "ideas"} icon={<Lightbulb size={16} />} onClick={() => run("ideas", async () => setIdeas((await ask<{ ideas: typeof ideas }>("ideas")).ideas))}>{t("Cadangkan idea", "Suggest ideas")}</Button>
              <Button busy={busy === "titles"} disabled={!f.idea.trim()} icon={<Type size={16} />} onClick={() => run("titles", async () => setTitles((await ask<{ titles: string[] }>("titles")).titles))}>{t("Cadangkan tajuk", "Suggest titles")}</Button>
            </div>
            <OptionSelect label={t("Kategori", "Category")} options={CATEGORIES} value={f.category} onChange={set("category")} />
          </> : <>
            <TextArea label={t("Subjek dan aksi", "Subject and action")} rows={4} value={m.subject} onChange={setPart("subject")} />
            <TextArea label={t("Latar", "Setting")} rows={2} value={m.background} onChange={setPart("background")} />
            <div className="grid grid-cols-2 gap-4"><OptionSelect label={t("Sudut kamera", "Camera angle")} blank={t("Bebas", "Any")} options={CAMERAS} value={m.camera} onChange={setPart("camera")} /><OptionSelect label={t("Pencahayaan", "Lighting")} blank={t("Bebas", "Any")} options={LIGHTS} value={m.lighting} onChange={setPart("lighting")} /></div>
          </>}
          <OptionSelect label={t("Gaya visual", "Visual style")} options={STYLES} value={f.style} onChange={(v) => { set("style")(v); setEdited(null); }} />
          <RatioPicker value={f.ratio} onChange={set("ratio")} />
          {mode === "story" && <><SelectField label={t("Bilangan babak", "Number of scenes")} value={f.sceneCount} onChange={set("sceneCount")} hint={t("Setiap babak menjadi satu gambar.", "Each scene becomes one picture.")}>{[1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20].map((n) => <option key={n}>{n}</option>)}</SelectField>
            <Button look="primary" className="w-full" busy={busy === "story"} icon={<BookOpen size={17} />} onClick={() => run("story", async () => setStory(await ask<Story>("story")))}>{story ? t("Tulis semula cerita", "Rewrite the story") : t("Tulis cerita", "Write the story")}</Button></>}
        </Panel>
        <div className="min-w-0 space-y-6">
          {mode === "single" ? <Panel className="space-y-4">
            <TextArea label={t("Prompt siap", "Finished prompt")} rows={8} value={composed} onChange={setEdited} />
            <TextArea label={t("Prompt negatif", "Negative prompt")} rows={2} value={m.negative} onChange={setPart("negative")} />
            <div className="flex flex-wrap gap-2">
              <Button look="primary" disabled={!composed.trim()} icon={<ImagePlus size={17} />} onClick={() => { handoff.set("generator", { prompt: composed, negative: m.negative, ratio: f.ratio }); router.push("/image-generator"); }}>{t("Guna dalam penjana", "Use in generator")}</Button>
              <Button disabled={!composed.trim()} icon={<Copy size={16} />} onClick={() => run("copy", () => navigator.clipboard.writeText(composed), t("Prompt disalin", "Prompt copied"))}>{t("Salin prompt", "Copy prompt")}</Button>
            </div>
            <div className="flex flex-wrap items-end gap-2 border-t border-line pt-4"><div className="min-w-48 flex-1"><TextField label={t("Simpan sebagai templat", "Save as a template")} placeholder={t("Nama templat", "Template name")} value={name} onChange={setName} maxLength={120} /></div>
              <Button disabled={!name.trim() || !composed.trim()} busy={busy === "template"} icon={<Save size={16} />} onClick={() => run("template", async () => { await api("/api/templates", "POST", { name, prompt: composed, negative_prompt: m.negative, style: f.style }); setName(""); templates.mutate(); }, t("Templat disimpan", "Template saved"))}>{t("Simpan templat", "Save template")}</Button></div>
            {!!templates.data?.length && <ul className="divide-y divide-line/60 border-t border-line">{templates.data.map((x) => <li key={x.id} className="flex items-center"><button className="min-h-12 min-w-0 flex-1 py-2 text-left hover:text-beige" onClick={() => { setEdited(x.prompt); setM((v) => ({ ...v, negative: x.negative_prompt })); }}><span className="block text-sm font-medium">{x.name}</span><span className="block truncate text-[13px] text-mute">{x.prompt}</span></button>
              <IconButton label={t(`Padam templat ${x.name}`, `Delete template ${x.name}`)} onClick={() => run("dt", async () => { await api(`/api/templates/${x.id}`, "DELETE"); templates.mutate(); }, t("Templat dipadam", "Template deleted"))}><Trash2 size={16} /></IconButton></li>)}</ul>}
          </Panel> : <>
            {ideas.length > 0 && <Panel><h2 className="mb-3 text-lg">{t("Pilih satu idea", "Choose an idea")}</h2><ul className="divide-y divide-line/60">{ideas.map((x, i) => <li key={i}><button className="w-full py-3 text-left hover:text-beige" onClick={() => { set("idea")(`${x.title}. ${x.idea}`); setIdeas([]); }}><span className="block font-medium">{x.title}</span><span className="block text-sm text-mute">{x.idea}</span></button></li>)}</ul></Panel>}
            {titles.length > 0 && <Panel><h2 className="mb-3 text-lg">{t("Pilih satu tajuk", "Choose a title")}</h2><div className="flex flex-wrap gap-2">{titles.map((x) => <Button key={x} onClick={() => { if (story) setStory({ ...story, title: x }); else set("idea")(`${x}. ${f.idea}`); setTitles([]); }}>{x}</Button>)}</div></Panel>}
            {busy === "story" && <div className="develop frame h-64" role="status" aria-label={t("Menulis cerita", "Writing the story")} />}
            {story && busy !== "story" && <Panel className="space-y-5">
              <div className="flex flex-wrap items-center justify-between gap-3"><h2 className="text-xl">{t("Semak cerita anda", "Review your story")}</h2><Button look="primary" busy={busy === "project"} icon={<Save size={17} />} onClick={saveStory}>{t("Simpan sebagai projek", "Save as project")}</Button></div>
              <TextField label={t("Tajuk", "Title")} value={story.title} maxLength={160} onChange={(title) => setStory({ ...story, title })} />
              <TextArea label={t("Rangka cerita", "Outline")} rows={4} value={story.outline} onChange={(outline) => setStory({ ...story, outline })} />
              <TextArea label={t("Prompt utama", "Main prompt")} rows={3} value={story.main_prompt} onChange={(main_prompt) => setStory({ ...story, main_prompt })} />
              {story.characters.length > 0 && <div><h3 className="mb-2 font-semibold">{t("Watak", "Characters")}</h3><ul className="space-y-2">{story.characters.map((c, i) => <li key={i} className="text-sm"><span className="font-medium">{c.name}</span> <span className="text-mute">{[c.description, c.age, c.face, c.hair, c.clothing].filter(Boolean).join(", ")}</span></li>)}</ul></div>}
              <ol className="space-y-5">{story.scenes.map((s, i) => <li key={i} className="grid gap-3 border-t border-line pt-5 sm:grid-cols-[2.5rem_1fr]"><span className="font-title text-2xl text-beige">{i + 1}</span><div className="space-y-3">
                <TextField label={t("Tajuk babak", "Scene title")} value={s.title} maxLength={160} onChange={(title) => editScene(i, { title })} />
                <TextArea label={t("Apa yang berlaku", "What happens")} rows={2} value={s.description} onChange={(description) => editScene(i, { description })} />
                <TextArea label={t("Prompt gambar", "Image prompt")} rows={3} value={s.image_prompt} onChange={(image_prompt) => editScene(i, { image_prompt })} />
                <TextArea label={t("Teks cerita", "Story text")} rows={2} value={s.narration} onChange={(narration) => editScene(i, { narration })} /></div></li>)}</ol>
            </Panel>}
            {!story && !busy && !ideas.length && !titles.length && <div className="frame px-6 py-14 text-center"><h2 className="text-xl">{t("Cerita anda akan ditulis di sini", "Your story will be written here")}</h2><p className="mx-auto mt-2 max-w-md text-mute">{t("Anda boleh menyemak dan mengubah semuanya sebelum mana-mana gambar dijana.", "You can review and change everything before any image is generated.")}</p></div>}
          </>}
        </div>
      </div>
    </>
  );
}
