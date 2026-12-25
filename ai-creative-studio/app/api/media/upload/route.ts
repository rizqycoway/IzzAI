import { z } from "zod";
import { route } from "@/lib/http/route";
import { finishUpload, MAX_UPLOAD_BYTES, startUpload, viewAssets } from "@/lib/media";
import { userClient } from "@/lib/supabase/server";
import { notFound } from "@/lib/errors";

export const maxDuration = 60;

/** Step 1: a one-time URL, so the file goes straight to storage and not through the function's 4.5 MB limit. */
export const POST = route({
  access: "user", limit: [120, 3600, "upload"],
  body: z.object({ mime: z.enum(["image/png", "image/jpeg", "image/webp"]), bytes: z.number().int().positive().max(MAX_UPLOAD_BYTES) }),
}, ({ user, body }) => startUpload(user.id, body.mime));

/** Step 2: the file is checked and re-encoded before it becomes part of the gallery. */
export const PUT = route({
  access: "user",
  body: z.object({ path: z.string().max(200), title: z.string().trim().max(200).default(""), projectId: z.uuid().nullable().default(null), characterId: z.uuid().nullable().default(null) }),
}, async ({ user, body }) => {
  const db = await userClient();
  for (const [table, id] of [["projects", body.projectId], ["characters", body.characterId]] as const) {
    if (id && !(await db.from(table).select("id").eq("id", id).maybeSingle()).data) throw notFound();
  }
  return (await viewAssets([await finishUpload(user.id, body.path, { title: body.title, project_id: body.projectId, character_id: body.characterId })]))[0];
});
