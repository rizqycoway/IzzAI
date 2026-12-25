import { route, must } from "@/lib/http/route";
import { withImages } from "@/lib/media";
import { projectSchema } from "@/lib/schemas";
import { userClient } from "@/lib/supabase/server";

export const GET = route({ access: "user" }, async () => {
  const rows = must(await (await userClient()).from("projects").select("*, scenes(image_asset_id, position)").order("updated_at", { ascending: false }).limit(200)) as any[];
  return withImages(rows.map(({ scenes, ...p }) => ({
    ...p, sceneCount: scenes.length, doneCount: scenes.filter((s: any) => s.image_asset_id).length,
    cover_id: scenes.sort((a: any, b: any) => a.position - b.position).find((s: any) => s.image_asset_id)?.image_asset_id ?? null,
  })), "cover_id");
});

export const POST = route({ access: "user", body: projectSchema }, async ({ body }) =>
  must(await (await userClient()).from("projects").insert(body).select().single()));
