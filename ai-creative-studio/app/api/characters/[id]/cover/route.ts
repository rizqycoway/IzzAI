import { z } from "zod";
import { route, must } from "@/lib/http/route";
import { ownAsset } from "@/lib/media";
import { userClient } from "@/lib/supabase/server";

/** The cover is the reference image sent along whenever this character appears. */
export const PUT = route({ access: "user", body: z.object({ assetId: z.uuid() }) }, async ({ params, body }) => {
  const asset = await ownAsset(body.assetId);
  must(await (await userClient()).from("characters").update({ cover_asset_id: asset.id }).eq("id", params.id).select("id").single());
});
