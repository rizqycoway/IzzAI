import { z } from "zod";
import { route, must } from "@/lib/http/route";
import { ownAsset, removeAsset, viewAssets, type Asset } from "@/lib/media";
import { userClient } from "@/lib/supabase/server";

export const GET = route({ access: "user" }, async ({ params }) => {
  const asset = await ownAsset(params.id);
  const root = asset.parent_id ?? asset.id;
  const versions = must(await (await userClient()).from("media_assets").select("*").or(`id.eq.${root},parent_id.eq.${root}`).order("version")) as Asset[];
  return { asset: (await viewAssets([asset]))[0], versions: await viewAssets(versions) };
});
export const PATCH = route({ access: "user", body: z.object({ title: z.string().trim().max(200), project_id: z.uuid().nullable() }).partial() }, async ({ params, body }) => {
  must(await (await userClient()).from("media_assets").update(body).eq("id", params.id).select("id").single());
});
export const DELETE = route({ access: "user" }, async ({ params }) => removeAsset(await ownAsset(params.id)));
