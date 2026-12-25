import "server-only";
import { createHash } from "node:crypto";
import { z } from "zod";
import type { Profile } from "../auth";
import { AppError, notFound } from "../errors";
import { must } from "../http/route";
import type { Asset } from "../media";
import { characterBlock, composePrompt } from "../prompt/compose";
import { chooseModel } from "../providers/router";
import type { Needs } from "../providers/select";
import { QUALITIES, RATIOS, type ImageTask } from "../providers/types";
import { adminClient } from "../supabase/admin";
import { userClient } from "../supabase/server";

export const generateSchema = z.object({
  prompt: z.string().trim().max(8000).default(""),
  negativePrompt: z.string().trim().max(2000).default(""),
  /** null means Auto Select. */
  modelRef: z.uuid().nullable().default(null),
  ratio: z.enum(RATIOS).nullable().default(null),
  quality: z.enum(QUALITIES).default("standard"),
  count: z.number().int().min(1).max(4).default(1),
  referenceIds: z.array(z.uuid()).max(8).default([]),
  characterIds: z.array(z.uuid()).max(6).default([]),
  projectId: z.uuid().nullable().default(null),
  sceneId: z.uuid().nullable().default(null),
  /** Set by the editor: the result becomes a new version of this image. */
  sourceId: z.uuid().nullable().default(null),
  /** Set by Character Studio: results are filed under this character. */
  characterId: z.uuid().nullable().default(null),
  idempotencyKey: z.string().min(8).max(100),
});
export type GenerateInput = z.infer<typeof generateSchema>;

export type JobParams = {
  prompt: string; negativePrompt: string; ratio: string | null; quality: "draft" | "standard" | "high"; task: ImageTask;
  referenceIds: string[]; sourceId: string | null; title: string; autoSelected: boolean;
};

export function needsOf(p: JobParams, count: number): Needs {
  return { task: p.task, ratio: p.ratio, references: p.referenceIds.length, count, quality: p.quality, negativePrompt: !!p.negativePrompt };
}

async function ownRows<T>(table: string, ids: string[]): Promise<T[]> {
  if (!ids.length) return [];
  const rows = must(await (await userClient()).from(table).select("*").in("id", ids)) as (T & { id: string })[];
  if (rows.length !== new Set(ids).size) throw notFound();
  return ids.map((id) => rows.find((r) => r.id === id)!);
}

export async function createImageJob(user: Profile, input: GenerateInput): Promise<{ jobId: string; duplicate: boolean }> {
  let { prompt, negativePrompt, projectId, ratio } = input;
  let characterIds = input.characterIds;
  let referenceIds = input.referenceIds;
  let title = prompt.slice(0, 80);

  if (input.sceneId) {
    const db = await userClient();
    const { data: scene } = await db.from("scenes").select("*, project:projects!inner(style, ratio), cast:scene_characters(character_id)").eq("id", input.sceneId).maybeSingle();
    if (!scene) throw notFound();
    prompt = composePrompt({ subject: scene.image_prompt || scene.description, background: scene.background, style: scene.project.style, camera: scene.camera_angle, lighting: scene.lighting });
    if (!(scene.image_prompt || scene.description).trim()) throw new AppError(400, "empty_prompt", { ms: "Tulis prompt gambar untuk babak ini dahulu.", en: "Write an image prompt for this scene first." });
    negativePrompt = scene.negative_prompt;
    projectId = scene.project_id;
    ratio = scene.project.ratio;
    referenceIds = scene.reference_asset_ids;
    characterIds = scene.cast.map((c: { character_id: string }) => c.character_id);
    title = scene.title || title;
  }
  if (!prompt) throw new AppError(400, "empty_prompt", { ms: "Tulis prompt dahulu.", en: "Write a prompt first." });
  if (projectId && !input.sceneId) await ownRows("projects", [projectId]);
  if (input.characterId) await ownRows("characters", [input.characterId]);

  const characters = await ownRows<any>("characters", characterIds);
  const covers = characters.map((c) => c.cover_asset_id).filter(Boolean) as string[];
  if (characters.length) prompt = `${prompt} ${characterBlock(characters, covers.length > 0)}`;
  // The image being edited must come first: adapters treat it as the base.
  referenceIds = [...new Set([...(input.sourceId ? [input.sourceId] : []), ...covers, ...referenceIds])].slice(0, 8);
  await ownRows<Asset>("media_assets", referenceIds);

  const params: JobParams = {
    prompt, negativePrompt, ratio, quality: input.quality, task: referenceIds.length ? "image_to_image" : "text_to_image",
    referenceIds, sourceId: input.sourceId, title, autoSelected: !input.modelRef,
  };
  const db = adminClient();
  const settings = must(await db.from("system_settings").select("default_image_provider_id").single());
  const model = await chooseModel({
    ...needsOf(params, input.count), preferredProviderId: user.default_provider_id, systemProviderId: settings.default_image_provider_id,
  }, input.modelRef);

  const fingerprint = createHash("sha256").update(JSON.stringify([params, input.count, input.modelRef, input.sceneId, projectId])).digest("hex");
  const result = must(await db.rpc("create_generation_job", {
    p_user: user.id, p_idempotency_key: input.idempotencyKey, p_fingerprint: fingerprint, p_provider: model.providerId, p_model: model.modelRef,
    p_count: input.count, p_params: params, p_project: projectId, p_scene: input.sceneId, p_character: input.characterId,
  })) as { job_id?: string; duplicate?: boolean; error?: string; used?: number; quota?: number; limit?: number };

  if (result.error === "quota") {
    throw new AppError(429, "quota", {
      ms: `Kuota harian anda ialah ${result.quota} gambar dan ${result.used} sudah digunakan. Kuota diset semula pada jam 12 tengah malam UTC.`,
      en: `Your daily quota is ${result.quota} images and ${result.used} are used. It resets at midnight UTC.`,
    });
  }
  if (result.error === "too_many_active") {
    throw new AppError(429, "too_many_active", { ms: `Tunggu salah satu daripada ${result.limit} kerja semasa selesai dahulu.`, en: `Wait for one of your ${result.limit} running jobs to finish first.` });
  }
  if (result.error || !result.job_id) throw new AppError(403, "suspended", { ms: "Akaun ini tidak boleh menjana gambar.", en: "This account can't generate images." });
  return { jobId: result.job_id, duplicate: !!result.duplicate };
}
