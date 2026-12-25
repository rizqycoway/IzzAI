import { route, must } from "@/lib/http/route";
import { userClient } from "@/lib/supabase/server";
export const DELETE = route({ access: "user" }, async ({ params }) => { must(await (await userClient()).from("prompt_templates").delete().eq("id", params.id).select("id").single()); });
