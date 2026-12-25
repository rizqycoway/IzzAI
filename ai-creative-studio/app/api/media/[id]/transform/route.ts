import { z } from "zod";
import { route } from "@/lib/http/route";
import { ingestImage, nextVersion, ownAsset, readFile, transformImage, viewAssets } from "@/lib/media";

const unit = z.number().min(0).max(1);
const body = z.object({
  rotate: z.union([z.literal(0), z.literal(90), z.literal(180), z.literal(270)]).default(0), flipX: z.boolean().default(false), flipY: z.boolean().default(false),
  crop: z.object({ x: unit, y: unit, width: unit.min(0.01), height: unit.min(0.01) }).optional(), width: z.number().int().min(16).max(8192).optional(),
});
export const maxDuration = 60;

/** Crop, rotate, flip and resize always make a new version. The original file is never written to. */
export const POST = route({ access: "user", body, limit: [120, 3600, "transform"] }, async ({ params, user, body }) => {
  const a = await ownAsset(params.id);
  const saved = await ingestImage(await transformImage(await readFile(a.storage_path), body), {
    user_id: user.id, source: "edited", title: a.title, prompt: a.prompt, project_id: a.project_id, character_id: a.character_id, ...(await nextVersion(a)),
  });
  return (await viewAssets([saved]))[0];
});
