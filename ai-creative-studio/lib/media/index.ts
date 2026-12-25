import "server-only";
import { randomUUID } from "node:crypto";
import sharp from "sharp";
import { AppError, notFound } from "../errors";
import { must } from "../http/route";
import { adminClient } from "../supabase/admin";
import { userClient } from "../supabase/server";

const FORMATS = { png: "image/png", jpeg: "image/jpeg", webp: "image/webp" } as const;
export const MAX_UPLOAD_BYTES = 20 * 1024 * 1024;
const MAX_PIXELS = 80_000_000;

export type Asset = {
  id: string; user_id: string; project_id: string | null; character_id: string | null; parent_id: string | null; version: number;
  source: "generated" | "uploaded" | "edited"; title: string; storage_path: string; thumb_path: string; mime_type: string;
  width: number; height: number; bytes: number; prompt: string; provider_name: string | null; model_id: string | null; created_at: string;
};
type NewAsset = Partial<Pick<Asset, "project_id" | "character_id" | "parent_id" | "version" | "title" | "prompt" | "provider_name" | "model_id">> & {
  user_id: string; source: Asset["source"]; generation_id?: string | null;
};

const bucket = () => adminClient().storage.from("media");
const open = (bytes: Buffer) => sharp(bytes, { limitInputPixels: MAX_PIXELS, failOn: "error" });

/** Trusts the decoded image, never the file name or the declared type. */
async function inspect(bytes: Buffer) {
  try {
    const meta = await open(bytes).metadata();
    const mime = FORMATS[meta.format as keyof typeof FORMATS];
    if (mime && meta.width && meta.height) return { mime, format: meta.format as keyof typeof FORMATS };
  } catch { /* not an image sharp can read */ }
  throw new AppError(415, "bad_image", { ms: "Fail ini bukan gambar PNG, JPG atau WebP yang sah.", en: "This file isn't a valid PNG, JPG or WebP image." });
}

/** Validates, normalises, makes a thumbnail, stores both files, then writes the row. */
export async function ingestImage(input: Buffer, row: NewAsset): Promise<Asset> {
  let { mime, format } = await inspect(input);
  let bytes = input;
  // Uploads are re-encoded, which applies the camera's rotation and drops EXIF such as GPS.
  if (row.source === "uploaded") bytes = await open(input).rotate().toFormat(format, format === "png" ? {} : { quality: 95 }).toBuffer();
  if (bytes.length > MAX_UPLOAD_BYTES) {
    bytes = await open(bytes).webp({ quality: 95 }).toBuffer();
    mime = "image/webp"; format = "webp";
  }
  const { width, height } = await open(bytes).metadata();
  const id = randomUUID();
  const base = `${row.user_id}/${id}`;
  const thumb = await open(bytes).resize(640, 640, { fit: "inside", withoutEnlargement: true }).webp({ quality: 80 }).toBuffer();
  const paths = { storage_path: `${base}/image.${format === "jpeg" ? "jpg" : format}`, thumb_path: `${base}/thumb.webp` };
  try {
    for (const [path, data, type] of [[paths.storage_path, bytes, mime], [paths.thumb_path, thumb, "image/webp"]] as const) {
      const { error } = await bucket().upload(path, data, { contentType: type, cacheControl: "31536000" });
      if (error) throw error;
    }
    return must(await adminClient().from("media_assets")
      .insert({ id, ...row, ...paths, mime_type: mime, width, height, bytes: bytes.length }).select().single()) as Asset;
  } catch (error) {
    await bucket().remove(Object.values(paths));
    throw error;
  }
}

export async function readFile(path: string): Promise<Buffer> {
  const { data, error } = await bucket().download(path);
  if (error) throw error;
  return Buffer.from(await data.arrayBuffer());
}

/** Loads one asset through the person's own session, so RLS decides whether they may have it. */
export async function ownAsset(id: string): Promise<Asset> {
  const db = await userClient();
  const { data } = await db.from("media_assets").select("*").eq("id", id).maybeSingle();
  if (!data) throw notFound();
  return data as Asset;
}

export async function signUrls(paths: string[], seconds = 3600): Promise<Map<string, string>> {
  const unique = [...new Set(paths)];
  if (!unique.length) return new Map();
  const { data, error } = await bucket().createSignedUrls(unique, seconds);
  if (error) throw error;
  return new Map(data.flatMap((d) => (d.path && d.signedUrl ? [[d.path, d.signedUrl]] : [])));
}

export type AssetView = Omit<Asset, "user_id" | "storage_path" | "thumb_path"> & { url: string; thumbUrl: string };

export async function viewAssets(assets: Asset[]): Promise<AssetView[]> {
  const urls = await signUrls(assets.flatMap((a) => [a.storage_path, a.thumb_path]));
  return assets.map(({ user_id: _u, storage_path, thumb_path, ...rest }) => ({ ...rest, url: urls.get(storage_path) ?? "", thumbUrl: urls.get(thumb_path) ?? "" }));
}

/** Attaches a signed view of the image each row points at. */
export async function withImages<T extends Record<string, any>>(rows: T[], key: keyof T & string): Promise<(T & { image: AssetView | null })[]> {
  const ids = rows.map((r) => r[key]).filter(Boolean);
  if (!ids.length) return rows.map((r) => ({ ...r, image: null }));
  const db = await userClient();
  const views = await viewAssets(must(await db.from("media_assets").select("*").in("id", ids)) as Asset[]);
  return rows.map((r) => ({ ...r, image: views.find((v) => v.id === r[key]) ?? null }));
}

export async function signedDownload(asset: Asset): Promise<string> {
  const name = (asset.title || "gambar").replace(/[^\p{L}\p{N} _-]/gu, "").trim().slice(0, 60) || "gambar";
  const { data, error } = await bucket().createSignedUrl(asset.storage_path, 300, { download: `${name}.${asset.storage_path.split(".").pop()}` });
  if (error) throw error;
  return data.signedUrl;
}

export async function removeAsset(asset: Asset) {
  const { error } = await bucket().remove([asset.storage_path, asset.thumb_path]);
  if (error) throw error;
  must(await adminClient().from("media_assets").delete().eq("id", asset.id).select("id"));
}

export async function startUpload(userId: string, mime: string) {
  const path = `${userId}/incoming/${randomUUID()}`;
  const { data, error } = await bucket().createSignedUploadUrl(path);
  if (error) throw error;
  return { path, url: data.signedUrl, mime };
}

export async function finishUpload(userId: string, path: string, meta: Omit<NewAsset, "user_id" | "source">): Promise<Asset> {
  if (!new RegExp(`^${userId}/incoming/[0-9a-f-]{36}$`).test(path)) throw notFound();
  const bytes = await readFile(path).catch(() => { throw notFound(); });
  try {
    if (bytes.length > MAX_UPLOAD_BYTES) throw new AppError(413, "too_large", { ms: "Gambar melebihi 20 MB.", en: "The image is larger than 20 MB." });
    return await ingestImage(bytes, { ...meta, user_id: userId, source: "uploaded" });
  } finally {
    await bucket().remove([path]);
  }
}

export async function nextVersion(asset: Asset): Promise<{ parent_id: string; version: number }> {
  const root = asset.parent_id ?? asset.id;
  const { data } = await adminClient().from("media_assets").select("version").eq("user_id", asset.user_id)
    .or(`id.eq.${root},parent_id.eq.${root}`).order("version", { ascending: false }).limit(1);
  return { parent_id: root, version: (data?.[0]?.version ?? 1) + 1 };
}

export type TransformOps = {
  rotate: 0 | 90 | 180 | 270; flipX: boolean; flipY: boolean;
  /** Fractions of the rotated image, so the preview size doesn't matter. */
  crop?: { x: number; y: number; width: number; height: number };
  width?: number;
};

export async function transformImage(bytes: Buffer, ops: TransformOps): Promise<Buffer> {
  const turned = await open(bytes).rotate(ops.rotate).toBuffer();
  let image = open(turned);
  if (ops.flipX) image = image.flop();
  if (ops.flipY) image = image.flip();
  const { width, height } = await open(turned).metadata();
  if (ops.crop) {
    const left = Math.min(Math.round(ops.crop.x * width), width - 1);
    const top = Math.min(Math.round(ops.crop.y * height), height - 1);
    image = open(await image.toBuffer()).extract({
      left, top,
      width: Math.max(1, Math.min(Math.round(ops.crop.width * width), width - left)),
      height: Math.max(1, Math.min(Math.round(ops.crop.height * height), height - top)),
    });
  }
  if (ops.width) image = open(await image.toBuffer()).resize({ width: ops.width });
  return image.toBuffer();
}
