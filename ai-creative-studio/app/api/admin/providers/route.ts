import { AppError } from "@/lib/errors";
import { route, must } from "@/lib/http/route";
import { apiKeySchema, checkConfig, getProvider, listProviders, modelSchema, providerSchema, storeCredential, testProvider } from "@/lib/providers/admin";
import { presets } from "@/lib/providers/registry";
import { adminClient } from "@/lib/supabase/admin";
import { z } from "zod";

export const maxDuration = 120;
export const GET = route({ access: "admin" }, async () => ({ providers: await listProviders(), presets }));

const body = providerSchema.extend({ api_key: apiKeySchema.nullable().default(null), models: z.array(modelSchema).min(1).max(30) });
export const POST = route({ access: "admin", body, limit: [30, 3600, "provider-add"] }, async ({ user, body }) => {
  const { api_key, models, ...provider } = body;
  checkConfig(provider);
  if (provider.auth_type !== "none" && !api_key) throw new AppError(400, "invalid", { ms: "Masukkan kunci API.", en: "Enter the API key." }, { field: "api_key" });
  const db = adminClient();
  const row = must(await db.from("api_providers").insert({ ...provider, created_by: user.id }).select("id").single());
  try {
    must(await db.from("provider_models").insert(models.map((m) => ({ ...m, provider_id: row.id, price_checked_at: m.price_amount === null ? null : new Date().toISOString().slice(0, 10) }))).select("id"));
    if (api_key) await storeCredential(row.id, api_key, user.id);
  } catch (error) {
    await db.from("api_providers").delete().eq("id", row.id);
    throw error;
  }
  const test = await testProvider(await getProvider(row.id));
  // The first provider that works becomes the default, so a new studio is usable straight away.
  if (test.ok) {
    const s = must(await db.from("system_settings").select("default_image_provider_id, default_text_provider_id").single());
    const patch: Record<string, string> = {};
    if (!s.default_image_provider_id && models.some((m) => m.tasks.includes("text_to_image"))) patch.default_image_provider_id = row.id;
    if (!s.default_text_provider_id && models.some((m) => m.tasks.includes("text"))) patch.default_text_provider_id = row.id;
    if (Object.keys(patch).length) await db.from("system_settings").update(patch).eq("id", 1);
  }
  return { provider: (await listProviders(row.id))[0], test };
});
