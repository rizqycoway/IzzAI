import { route, must } from "@/lib/http/route";
import { adminClient } from "@/lib/supabase/admin";

export const GET = route({ access: "admin" }, async ({ req }) => {
  const days = Math.min(Math.max(Number(req.nextUrl.searchParams.get("days")) || 14, 1), 90);
  const from = new Date(Date.now() - (days - 1) * 86_400_000);
  from.setUTCHours(0, 0, 0, 0);
  const db = adminClient();
  const [users, byModel, byDay, failed, settings] = await Promise.all([
    db.rpc("admin_user_stats"), db.rpc("usage_by_model", { p_from: from.toISOString() }), db.rpc("usage_by_day", { p_from: from.toISOString() }),
    db.from("generation_jobs").select("id, created_at, error_code, error_message, params->>title, user:profiles(email), provider:api_providers(name)").eq("status", "failed").order("created_at", { ascending: false }).limit(50),
    db.from("system_settings").select("*").single(),
  ]);
  return { days, users: must(users), byModel: must(byModel), byDay: must(byDay), failed: must(failed), settings: must(settings) };
});
