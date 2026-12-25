import { z } from "zod";
import { route, must } from "@/lib/http/route";
import { adminClient } from "@/lib/supabase/admin";
export const PATCH = route({
  access: "admin", body: z.object({ daily_image_quota: z.number().int().min(0).max(100000), max_active_jobs: z.number().int().min(1).max(50), signups_open: z.boolean() }).partial(),
}, async ({ body }) => must(await adminClient().from("system_settings").update({ ...body, updated_at: new Date().toISOString() }).eq("id", 1).select().single()));
