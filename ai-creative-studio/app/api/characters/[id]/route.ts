import { notFound } from "@/lib/errors";
import { route, must } from "@/lib/http/route";
import { viewAssets, type Asset } from "@/lib/media";
import { characterSchema } from "@/lib/schemas";
import { userClient } from "@/lib/supabase/server";

export const GET = route({ access: "user" }, async ({ params }) => {
  const db = await userClient();
  const { data: character } = await db.from("characters").select("*").eq("id", params.id).maybeSingle();
  if (!character) throw notFound();
  return { character, images: await viewAssets(must(await db.from("media_assets").select("*").eq("character_id", params.id).order("created_at", { ascending: false }).limit(60)) as Asset[]) };
});
export const PATCH = route({ access: "user", body: characterSchema }, async ({ params, body }) =>
  must(await (await userClient()).from("characters").update(body).eq("id", params.id).select().single()));
export const DELETE = route({ access: "user" }, async ({ params }) => {
  must(await (await userClient()).from("characters").delete().eq("id", params.id).select("id").single());
});
