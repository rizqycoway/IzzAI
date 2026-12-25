import { notFound } from "@/lib/errors";
import { route, must } from "@/lib/http/route";
import { userClient } from "@/lib/supabase/server";

export const POST = route({ access: "user" }, async ({ params }) => {
  const db = await userClient();
  const { data } = await db.from("scenes").select("*, cast:scene_characters(character_id)").eq("id", params.id).maybeSingle();
  if (!data) throw notFound();
  const { id: _i, cast, created_at: _c, updated_at: _u, user_id: _w, ...scene } = data;
  const copy = must(await db.from("scenes").insert({ ...scene, image_asset_id: null }).select("id").single());
  if (cast.length) must(await db.from("scene_characters").insert(cast.map((c: any) => ({ scene_id: copy.id, character_id: c.character_id }))).select("scene_id"));
  // Put the copy right after the original.
  const all = must(await db.from("scenes").select("id").eq("project_id", scene.project_id).neq("id", copy.id).order("position").order("created_at"));
  const ids = all.flatMap((s) => (s.id === params.id ? [s.id, copy.id] : [s.id]));
  const { error } = await db.rpc("reorder_scenes", { p_project: scene.project_id, p_ids: ids });
  if (error) throw error;
  return { id: copy.id };
});
