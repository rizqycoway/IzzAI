import { z } from "zod";
import { AppError } from "@/lib/errors";
import { route, must } from "@/lib/http/route";
import { checkConfig, getProvider, listProviders, providerSchema } from "@/lib/providers/admin";
import { adminClient } from "@/lib/supabase/admin";

const s = providerSchema.shape;
const body = z.object({
  name: s.name, categories: s.categories, base_url: s.base_url, endpoint: s.endpoint.unwrap(), auth_type: s.auth_type, auth_header: s.auth_header.unwrap(),
  config: s.config.unwrap(), docs_url: s.docs_url.unwrap(), enabled: z.boolean(), default_for: z.enum(["image", "text"]),
}).partial();

export const PATCH = route({ access: "admin", body }, async ({ params, body: { default_for, ...patch } }) => {
  const db = adminClient();
  const row = await getProvider(params.id);
  checkConfig({ ...row, ...patch } as any);
  if (default_for) must(await db.from("system_settings").update({ [`default_${default_for}_provider_id`]: row.id }).eq("id", 1).select("id").single());
  if (Object.keys(patch).length) {
    // A stored key must never be sent to a host it wasn't entered for.
    const moved = patch.base_url && new URL(patch.base_url).origin !== new URL(row.base_url).origin;
    if (moved) {
      const { error } = await db.from("api_credentials").delete().eq("provider_id", row.id);
      if (error) throw error;
    }
    const connectionChanged = ["base_url", "endpoint", "auth_type", "auth_header", "config"].some((k) => k in patch && JSON.stringify((patch as any)[k]) !== JSON.stringify((row as any)[k]));
    must(await db.from("api_providers").update({ ...patch, ...(connectionChanged ? { status: "untested" } : {}) }).eq("id", row.id).select("id").single());
  }
  return (await listProviders(row.id))[0];
});

export const DELETE = route({ access: "admin" }, async ({ params }) => {
  const rows = must(await adminClient().from("api_providers").delete().eq("id", params.id).select("id"));
  if (!rows.length) throw new AppError(404, "not_found", { ms: "Penyedia ini tidak dijumpai.", en: "This provider wasn't found." });
});
