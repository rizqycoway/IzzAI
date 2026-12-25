import { z } from "zod";
import { badRequest, notFound } from "@/lib/errors";
import { route, must } from "@/lib/http/route";
import { sceneSchema } from "@/lib/schemas";
import { userClient } from "@/lib/supabase/server";

export const POST = route({ access: "user", body: z.object({ scenes: z.array(sceneSchema).min(1).max(20) }) }, async ({ params, body }) => {
  const db = await userClient();
  const { data: project } = await db.from("projects").select("id, scenes(position)").eq("id", params.id).maybeSingle();
  if (!project) throw notFound();
  if (project.scenes.length + body.scenes.length > 100) throw badRequest("Satu projek boleh memuatkan sehingga 100 babak.", "A project can hold up to 100 scenes.");
  const last = Math.max(0, ...project.scenes.map((s) => s.position));
  const created = must(await db.from("scenes").insert(body.scenes.map(({ character_ids: _c, ...s }, i) => ({
    title: "", description: "", background: "", image_prompt: "", negative_prompt: "", camera_angle: "", lighting: "", narration: "", reference_asset_ids: [], image_asset_id: null,
    ...s, project_id: params.id, position: last + i + 1,
  }))).select("id, position").order("position"));
  const cast = created.flatMap((s, i) => (body.scenes[i].character_ids ?? []).map((character_id) => ({ scene_id: s.id, character_id })));
  if (cast.length) must(await db.from("scene_characters").insert(cast).select("scene_id"));
  return { ids: created.map((s) => s.id) };
});

/** New order: the full list of scene ids. */
export const PUT = route({ access: "user", body: z.object({ ids: z.array(z.uuid()).min(1).max(100) }) }, async ({ params, body }) => {
  const { error } = await (await userClient()).rpc("reorder_scenes", { p_project: params.id, p_ids: body.ids });
  if (error) throw error;
});
