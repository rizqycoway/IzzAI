import { route, must } from "@/lib/http/route";
import { withImages } from "@/lib/media";
import { characterSchema } from "@/lib/schemas";
import { userClient } from "@/lib/supabase/server";

export const GET = route({ access: "user" }, async () =>
  withImages(must(await (await userClient()).from("characters").select("*").order("updated_at", { ascending: false }).limit(200)), "cover_asset_id"));
export const POST = route({ access: "user", body: characterSchema }, async ({ body }) =>
  must(await (await userClient()).from("characters").insert(body).select().single()));
