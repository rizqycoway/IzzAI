import { notFound } from "@/lib/errors";
import { route, must } from "@/lib/http/route";
import { sceneSchema } from "@/lib/schemas";
import { userClient } from "@/lib/supabase/server";

export const PATCH = route({ access: "user", body: sceneSchema }, async ({ params, body: { character_ids, ...fields } }) => {
  const db = await userClient();
  const { data: scene } = await db.from("scenes").select("id").eq("id", params.id).maybeSingle();
  if (!scene) throw notFound();
  if (Object.keys(fields).length) must(await db.from("scenes").update(fields).eq("id", params.id).select("id").single());
  if (character_ids) {
    const { error } = await db.from("scene_characters").delete().eq("scene_id", params.id);
    if (error) throw error;
    if (character_ids.length) must(await db.from("scene_characters").insert(character_ids.map((character_id) => ({ scene_id: params.id, character_id }))).select("scene_id"));
  }
});
export const DELETE = route({ access: "user" }, async ({ params }) => {
  must(await (await userClient()).from("scenes").delete().eq("id", params.id).select("id").single());
});
