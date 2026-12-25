import { z } from "zod";
import { badRequest } from "@/lib/errors";
import { route, must } from "@/lib/http/route";
import { adminClient } from "@/lib/supabase/admin";

export const PATCH = route({
  access: "admin", body: z.object({ role: z.enum(["user", "admin"]), is_suspended: z.boolean(), daily_image_quota: z.number().int().min(0).max(100000).nullable() }).partial(),
}, async ({ params, user, body }) => {
  // Keeps at least one working administrator: whoever is making the change.
  if (params.id === user.id && (body.role === "user" || body.is_suspended)) throw badRequest("Anda tidak boleh membuang akses pentadbir anda sendiri.", "You can't remove your own administrator access.");
  const db = adminClient();
  const profile = must(await db.from("profiles").update(body).eq("id", params.id).select("id, role, is_suspended, daily_image_quota").single());
  if (body.is_suspended !== undefined) {
    const { error } = await db.auth.admin.updateUserById(params.id, { ban_duration: body.is_suspended ? "876000h" : "none" });
    if (error) throw error;
  }
  return profile;
});
