"use client";
import type { Bilingual } from "./errors";

export class ApiError extends Error {
  constructor(readonly code: string, readonly text: Bilingual, readonly field?: string) { super(text.en); }
}
const OFFLINE: Bilingual = { ms: "Tidak dapat menghubungi pelayan. Semak sambungan internet anda.", en: "Can't reach the server. Check your internet connection." };

export async function api<T = any>(path: string, method = "GET", body?: unknown): Promise<T> {
  let response: Response;
  try {
    response = await fetch(path, { method, headers: body === undefined ? undefined : { "Content-Type": "application/json" }, body: body === undefined ? undefined : JSON.stringify(body) });
  } catch { throw new ApiError("offline", OFFLINE); }
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    if (response.status === 401 && data?.error?.code === "signed_out") window.location.assign("/login");
    throw new ApiError(data?.error?.code ?? "internal", data?.error?.text ?? OFFLINE, data?.error?.field);
  }
  return data as T;
}

export async function uploadImage(file: File, meta: { projectId?: string; characterId?: string } = {}) {
  if (!["image/png", "image/jpeg", "image/webp"].includes(file.type)) throw new ApiError("bad_image", { ms: "Pilih gambar PNG, JPG atau WebP.", en: "Choose a PNG, JPG or WebP image." });
  if (file.size > 20 * 1024 * 1024) throw new ApiError("too_large", { ms: "Gambar melebihi 20 MB. Kecilkan dahulu.", en: "The image is larger than 20 MB. Make it smaller first." });
  const slot = await api<{ path: string; url: string }>("/api/media/upload", "POST", { mime: file.type, bytes: file.size });
  const sent = await fetch(slot.url, { method: "PUT", headers: { "Content-Type": file.type }, body: file }).catch(() => null);
  if (!sent?.ok) throw new ApiError("upload", { ms: "Muat naik terhenti. Cuba lagi.", en: "The upload stopped. Try again." });
  return api<AssetView>("/api/media/upload", "PUT", { path: slot.path, title: file.name.replace(/\.[^.]+$/, "").slice(0, 200), ...meta });
}

export type AssetView = import("./media").AssetView;
export type JobView = import("./jobs/view").JobView;
export type Candidate = import("./providers/select").Candidate;
export type Profile = import("./auth").Profile;
export type Scene = {
  id: string; project_id: string; title: string; description: string; background: string; image_prompt: string; negative_prompt: string; camera_angle: string; lighting: string;
  narration: string; reference_asset_ids: string[]; image_asset_id: string | null; character_ids: string[]; image: AssetView | null;
};
export type Project = { id: string; title: string; description: string; category: string; style: string; ratio: string; updated_at: string };
export type Character = {
  id: string; name: string; description: string; face: string; hair: string; clothing: string; accessories: string; age: string; style: string; personality: string;
  cover_asset_id: string | null; image?: AssetView | null;
};

/** Hands a prompt or image from one workspace to the next. */
export const handoff = {
  set: (key: string, value: unknown) => sessionStorage.setItem(`handoff:${key}`, JSON.stringify(value)),
  take: <T,>(key: string): T | null => {
    const raw = sessionStorage.getItem(`handoff:${key}`);
    sessionStorage.removeItem(`handoff:${key}`);
    try { return raw ? (JSON.parse(raw) as T) : null; } catch { return null; }
  },
};
