import { notFound } from "@/lib/errors";
import { route, must } from "@/lib/http/route";
import { userClient } from "@/lib/supabase/server";

export const POST = route({ access: "user" }, async ({ params }) => {
  const db = await userClient();
  const { data } = await db.from("characters").select("*").eq("id", params.id).maybeSingle();
  if (!data) throw notFound();
  const { id: _i, user_id: _u, created_at: _c, updated_at: _d, ...rest } = data;
  return must(await db.from("characters").insert({ ...rest, name: `${rest.name.slice(0, 116)} (2)` }).select().single());
});
