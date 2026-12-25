import { AppError } from "@/lib/errors";
import { route, must } from "@/lib/http/route";
import { getProvider, modelSchema } from "@/lib/providers/admin";
import { ERROR_TEXT, ProviderError } from "@/lib/providers/errors";
import { adapters } from "@/lib/providers/registry";
import { providerContext } from "@/lib/providers/router";
import { adminClient } from "@/lib/supabase/admin";

/** The provider's own current list, for picking a model that really exists. */
export const GET = route({ access: "admin", limit: [30, 60, "provider-models"] }, async ({ params }) => {
  const row = await getProvider(params.id);
  const adapter = adapters[row.adapter_type];
  if (!adapter.listModels) return { supported: false, models: [] };
  try {
    return { supported: true, models: await adapter.listModels(await providerContext(row)) };
  } catch (error) {
    if (error instanceof ProviderError) throw new AppError(502, `provider_${error.kind}`, ERROR_TEXT[error.kind]);
    throw error;
  }
});

/** Adds a model, or replaces the settings of one with the same ID. */
export const PUT = route({ access: "admin", body: modelSchema }, async ({ params, body }) => {
  const db = adminClient();
  if (body.is_default) {
    const isText = body.tasks.includes("text");
    const others = must(await db.from("provider_models").select("id, tasks").eq("provider_id", params.id).eq("is_default", true).neq("model_id", body.model_id));
    const same = others.filter((m) => m.tasks.includes("text") === isText).map((m) => m.id);
    if (same.length) must(await db.from("provider_models").update({ is_default: false }).in("id", same).select("id"));
  }
  return must(await db.from("provider_models").upsert({
    ...body, provider_id: params.id, price_checked_at: body.price_amount === null ? null : new Date().toISOString().slice(0, 10),
  }, { onConflict: "provider_id,model_id" }).select().single());
});
