import "server-only";
import { notFound } from "./errors";
import { must } from "./http/route";
import { viewAssets, withImages, type Asset } from "./media";
import { userClient } from "./supabase/server";

export async function loadProject(id: string) {
  const db = await userClient();
  const { data: project, error } = await db.from("projects").select("*").eq("id", id).maybeSingle();
  if (error || !project) throw notFound();
  const [scenes, assets] = await Promise.all([
    db.from("scenes").select("*, cast:scene_characters(character_id)").eq("project_id", id).order("position").order("created_at"),
    db.from("media_assets").select("*").eq("project_id", id).order("created_at", { ascending: false }).limit(200),
  ]);
  const rows = (must(scenes) as any[]).map(({ cast, ...s }) => ({ ...s, character_ids: cast.map((c: any) => c.character_id) }));
  return { project, scenes: await withImages(rows, "image_asset_id"), assets: await viewAssets(must(assets) as Asset[]) };
}
