import { route, must } from "@/lib/http/route";
import { adminClient } from "@/lib/supabase/admin";
export const DELETE = route({ access: "admin" }, async ({ params }) => { must(await adminClient().from("provider_models").delete().eq("id", params.id).select("id").single()); });
