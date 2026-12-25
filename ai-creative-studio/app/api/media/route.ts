import { route, must } from "@/lib/http/route";
import { viewAssets, type Asset } from "@/lib/media";
import { userClient } from "@/lib/supabase/server";

const PAGE = 40;
export const GET = route({ access: "user" }, async ({ req }) => {
  const q = req.nextUrl.searchParams;
  const page = Math.min(Math.max(Number(q.get("page")) || 0, 0), 1000);
  let query = (await userClient()).from("media_assets").select("*", { count: "exact" });
  const kind = q.get("kind");
  if (kind === "images") query = query.neq("source", "uploaded");
  if (kind === "references") query = query.eq("source", "uploaded");
  if (kind === "characters") query = query.not("character_id", "is", null);
  if (kind === "projects") query = query.not("project_id", "is", null);
  if (/^[0-9a-f-]{36}$/.test(q.get("project") ?? "")) query = query.eq("project_id", q.get("project"));
  // Only letters, digits and spaces reach the filter string, so its syntax can't be altered.
  const search = (q.get("search") ?? "").replace(/[^\p{L}\p{N} ]/gu, " ").trim().slice(0, 80);
  if (search) query = query.or(`title.ilike.%${search}%,prompt.ilike.%${search}%`);
  const sort = q.get("sort");
  query = sort === "oldest" ? query.order("created_at") : sort === "title" ? query.order("title").order("created_at") : query.order("created_at", { ascending: false });
  const result = await query.range(page * PAGE, page * PAGE + PAGE - 1);
  if (result.error && (result.error as { code?: string }).code === "PGRST103") return { items: [], total: 0, pageSize: PAGE };
  return { items: await viewAssets(must(result) as Asset[]), total: result.count ?? 0, pageSize: PAGE };
});
