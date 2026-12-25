"use client";
import { strToU8, zip, type Zippable } from "fflate";
import { api, ApiError, type AssetView, type Character, type Project, type Scene } from "./client";

const slug = (s: string, fallback: string) => s.normalize("NFKD").replace(/[^\w]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 60).toLowerCase() || fallback;
const pad = (n: number) => String(n).padStart(2, "0");

/** Built in the browser from signed URLs, so large projects never pass through a serverless function. */
export async function exportProject(id: string, onProgress: (done: number, total: number) => void) {
  const [{ project, scenes, assets }, everyone] = await Promise.all([
    api<{ project: Project; scenes: Scene[]; assets: AssetView[] }>(`/api/projects/${id}`), api<Character[]>("/api/characters"),
  ]);
  const cast = everyone.filter((c) => scenes.some((s) => s.character_ids.includes(c.id)));
  const files: Zippable = {};
  const wanted = new Map<string, AssetView>();
  const add = (path: string, a?: AssetView | null) => a && wanted.set(`${path}.${a.mime_type.split("/")[1].replace("jpeg", "jpg")}`, a);
  const inScene = new Set<string>();
  scenes.forEach((s, i) => { if (s.image) { inScene.add(s.image.id); add(`babak/${pad(i + 1)}-${slug(s.title, "babak")}`, s.image); } });
  assets.filter((a) => !inScene.has(a.id)).forEach((a, i) => add(`gambar/${pad(i + 1)}-${slug(a.title, "gambar")}`, a));
  cast.forEach((c) => add(`watak/${slug(c.name, c.id)}`, c.image));

  let done = 0;
  onProgress(0, wanted.size);
  const queue = [...wanted];
  await Promise.all(Array.from({ length: 4 }, async () => {
    for (let next = queue.shift(); next; next = queue.shift()) {
      const r = await fetch(next[1].url).catch(() => null);
      if (!r?.ok) throw new ApiError("export", { ms: "Satu gambar gagal dimuat turun. Cuba eksport semula.", en: "An image couldn't be downloaded. Try exporting again." });
      // Images are already compressed, so storing them is as small and much faster.
      files[next[0]] = [new Uint8Array(await r.arrayBuffer()), { level: 0 }];
      onProgress(++done, wanted.size);
    }
  }));

  const name = (cid: string) => everyone.find((c) => c.id === cid)?.name ?? "";
  files["cerita.md"] = strToU8([`# ${project.title}`, "", project.description, "", ...scenes.flatMap((s, i) => [
    `## ${i + 1}. ${s.title}`, "", s.description, "", s.narration && `> ${s.narration}`, "", s.character_ids.length ? `Watak: ${s.character_ids.map(name).join(", ")}` : "",
    s.background && `Latar: ${s.background}`, `Prompt: ${s.image_prompt}`, s.negative_prompt && `Prompt negatif: ${s.negative_prompt}`, "",
  ])].join("\n"));
  const plain = ({ image: _i, ...s }: Scene) => s;
  files["projek.json"] = strToU8(JSON.stringify({ project, scenes: scenes.map(plain), characters: cast.map(({ image: _i, ...c }) => c), images: [...wanted].map(([file, a]) => ({ file, id: a.id, prompt: a.prompt, provider: a.provider_name, model: a.model_id })) }, null, 2));
  const data = await new Promise<Uint8Array>((ok, no) => zip(files, (e, d) => (e ? no(e) : ok(d))));
  const url = URL.createObjectURL(new Blob([data as BlobPart], { type: "application/zip" }));
  const a = Object.assign(document.createElement("a"), { href: url, download: `${slug(project.title, "projek")}.zip` });
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 60_000);
}
