import "server-only";
import { z } from "zod";
import { AppError, notFound } from "../errors";
import { must } from "../http/route";
import { lastFour, sealSecret } from "../security/crypto";
import { assertPublicUrl } from "../security/outbound";
import { redact } from "../security/redact";
import { adminClient } from "../supabase/admin";
import { customConfigSchema } from "./custom/schema";
import { ERROR_TEXT, ProviderError } from "./errors";
import { adapters } from "./registry";
import { providerContext, type ProviderRow } from "./router";
import { ADAPTER_TYPES, CATEGORIES, QUALITIES, RATIOS, type ConnectionTest } from "./types";

const publicUrl = z.string().trim().max(300).refine((v) => { try { assertPublicUrl(v); return true; } catch { return false; } }, "must be a public https:// address");
const header = z.string().trim().max(60).regex(/^[A-Za-z][A-Za-z0-9-]*$/, "must be a header name").refine((v) => !/^(host|cookie|content-length|content-type|transfer-encoding|connection)$/i.test(v), "can't be used for a key");
/** Printable ASCII without spaces: anything else can't travel in a header and is usually a bad paste. */
export const apiKeySchema = z.string().trim().min(8).max(500).regex(/^[\x21-\x7e]+$/, "contains spaces or unusual characters");

export const modelSchema = z.object({
  model_id: z.string().trim().min(1).max(200), label: z.string().trim().max(120).default(""), tasks: z.array(z.enum(["text_to_image", "image_to_image", "text"])).min(1),
  ratios: z.array(z.enum(RATIOS)).default([]), qualities: z.array(z.enum(QUALITIES)).default([]), max_references: z.number().int().min(0).max(20).default(0),
  max_outputs: z.number().int().min(1).max(8).default(1), negative_prompt: z.boolean().default(false), enabled: z.boolean().default(true), is_default: z.boolean().default(false),
  price_amount: z.number().min(0).max(1000).nullable().default(null), price_currency: z.string().trim().regex(/^[A-Z]{3}$/).default("USD"), price_source_url: z.url().max(300).nullable().default(null),
}).refine((m) => m.price_amount === null || m.price_source_url, { message: "add the official page this price comes from", path: ["price_source_url"] });

export const providerSchema = z.object({
  name: z.string().trim().min(1).max(80), adapter_type: z.enum(ADAPTER_TYPES), categories: z.array(z.enum(CATEGORIES)).min(1), base_url: publicUrl,
  endpoint: z.string().trim().max(300).nullable().default(null), auth_type: z.enum(["bearer", "header", "none"]), auth_header: header.nullable().default(null),
  config: z.record(z.string(), z.unknown()).default({}), docs_url: z.url({ protocol: /^https$/ }).max(300).nullable().default(null), enabled: z.boolean().default(true),
});

export function checkConfig(p: Partial<z.infer<typeof providerSchema>>) {
  if (p.auth_type === "header" && !p.auth_header) throw new AppError(400, "invalid", { ms: "Masukkan nama header untuk kunci API.", en: "Enter the header name for the API key." }, { field: "auth_header" });
  if (p.adapter_type !== "custom") return;
  const parsed = customConfigSchema.safeParse(p.config);
  if (parsed.success) return;
  const issue = parsed.error.issues[0];
  throw new AppError(400, "invalid", { ms: `Konfigurasi tersuai: semak "${issue.path.join(".")}".`, en: `Custom configuration, "${issue.path.join(".")}": ${issue.message}` }, { field: "config" });
}

export async function storeCredential(providerId: string, apiKey: string, adminId: string) {
  const db = adminClient();
  const { data: old } = await db.from("api_credentials").select("version").eq("provider_id", providerId).maybeSingle();
  must(await db.from("api_credentials").upsert({
    provider_id: providerId, ...sealSecret(apiKey, providerId), last_four: lastFour(apiKey), version: (old?.version ?? 0) + 1, created_by: adminId, rotated_at: new Date().toISOString(),
  }, { onConflict: "provider_id" }).select("id").single());
}

export async function getProvider(id: string): Promise<ProviderRow> {
  const { data } = await adminClient().from("api_providers").select("*").eq("id", id).maybeSingle();
  if (!data) throw notFound();
  return data as ProviderRow;
}

/** Admin view of providers. The credential is reduced to a mask here, on the server. */
export async function listProviders(id?: string) {
  const db = adminClient();
  let query = db.from("api_providers").select("*, models:provider_models(*), credential:api_credentials(last_four, version, rotated_at)").order("created_at");
  if (id) query = query.eq("id", id);
  const [providers, errors, settings] = await Promise.all([
    query,
    db.from("usage_logs").select("provider_id, model_id, error_code, error_message, created_at").eq("succeeded", false).not("provider_id", "is", null).order("created_at", { ascending: false }).limit(100),
    db.from("system_settings").select("default_image_provider_id, default_text_provider_id").single(),
  ]);
  const defaults = must(settings);
  return (must(providers) as any[]).map(({ credential, ...p }) => ({
    ...p, models: p.models.sort((a: any, b: any) => a.created_at.localeCompare(b.created_at)),
    credential: credential ? { masked: `••••••••${credential.last_four}`, version: credential.version, rotatedAt: credential.rotated_at } : null,
    isDefaultImage: defaults.default_image_provider_id === p.id, isDefaultText: defaults.default_text_provider_id === p.id,
    recentErrors: (errors.data ?? []).filter((e) => e.provider_id === p.id).slice(0, 5),
  }));
}

/** Runs the adapter's real checks. With `candidateKey` it tests a key before that key is stored. */
export async function testProvider(row: ProviderRow, candidateKey?: string): Promise<ConnectionTest & { message: { ms: string; en: string } }> {
  const db = adminClient();
  const { data: models } = await db.from("provider_models").select("model_id").eq("provider_id", row.id).eq("enabled", true).limit(8);
  let result: ConnectionTest;
  try {
    result = await adapters[row.adapter_type].testConnection(await providerContext(row, candidateKey), (models ?? []).map((m) => m.model_id));
  } catch (error) {
    if (!(error instanceof ProviderError)) throw error;
    result = { ok: false, errorKind: error.kind, checks: [{ name: "auth", state: error.kind === "not_configured" ? "failed" : "skipped", detail: error.message }] };
  }
  result.checks = result.checks.map((c) => ({ ...c, detail: c.detail && redact(c.detail, [candidateKey]).slice(0, 300) }));
  const message = result.ok ? { ms: "Bersambung. Penyedia menerima kunci ini.", en: "Connected. The provider accepted this key." } : ERROR_TEXT[result.errorKind ?? "unavailable"];
  const full = { ...result, message };
  if (!candidateKey || result.ok) {
    // One missing model doesn't make the whole provider unusable; a rejected key does.
    const usable = result.ok || result.checks.some((c) => c.name === "auth" && c.state === "passed");
    await db.from("api_providers").update({ status: usable ? "connected" : "error", last_tested_at: new Date().toISOString(), last_test_result: full }).eq("id", row.id);
  }
  return full;
}
