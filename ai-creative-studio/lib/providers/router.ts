import "server-only";
import { AppError, type Bilingual } from "../errors";
import { openSecret } from "../security/crypto";
import { adminClient } from "../supabase/admin";
import { must } from "../http/route";
import { ProviderError } from "./errors";
import { adapters } from "./registry";
import { rankCandidates, unsuitable, type Candidate, type Needs, type Rejection } from "./select";
import type { AdapterType, ProviderAdapter, ProviderContext } from "./types";

export type ProviderRow = {
  id: string; name: string; adapter_type: AdapterType; categories: string[]; base_url: string; endpoint: string | null;
  auth_type: ProviderContext["authType"]; auth_header: string | null; config: Record<string, unknown>; docs_url: string | null;
  enabled: boolean; status: Candidate["status"]; last_tested_at: string | null; last_test_result: unknown;
};

/** Every model of every enabled provider. Knows whether a credential exists, never what it is. */
export async function loadCandidates(): Promise<Candidate[]> {
  const rows = must(await adminClient().from("provider_models")
    .select("*, provider:api_providers!inner(id, name, status, enabled, auth_type, credential:api_credentials(id))")
    .eq("enabled", true).eq("provider.enabled", true).order("created_at"));
  return rows.map((m: any) => ({
    providerId: m.provider.id, providerName: m.provider.name, status: m.provider.status,
    hasCredential: m.provider.auth_type === "none" || !!m.provider.credential,
    modelRef: m.id, modelId: m.model_id, tasks: m.tasks, ratios: m.ratios, qualities: m.qualities,
    maxReferences: m.max_references, maxOutputs: m.max_outputs, negativePrompt: m.negative_prompt, isDefault: m.is_default,
    price: m.price_amount === null ? null : { amount: Number(m.price_amount), currency: m.price_currency },
  }));
}

const REASON: Record<Rejection, Bilingual> = {
  task: { ms: "Model ini tidak menyokong tugas tersebut.", en: "This model doesn't support that task." },
  ratio: { ms: "Model ini tidak menyokong nisbah tersebut. Pilih nisbah lain.", en: "This model doesn't support that aspect ratio. Choose another." },
  references: { ms: "Terlalu banyak gambar rujukan untuk model ini.", en: "Too many reference images for this model." },
  count: { ms: "Model ini tidak boleh menjana sebanyak itu serentak.", en: "This model can't make that many images at once." },
  credential: { ms: "Penyedia ini belum mempunyai kunci API.", en: "This provider has no API key yet." },
  excluded: { ms: "Model ini sudah dicuba.", en: "This model was already tried." },
  disconnected: { ms: "Sambungan penyedia ini gagal. Pentadbir perlu mengujinya semula.", en: "This provider's connection failed. An administrator needs to test it again." },
};

export async function chooseModel(needs: Needs, explicitModelRef?: string | null): Promise<Candidate> {
  const candidates = await loadCandidates();
  if (explicitModelRef) {
    const chosen = candidates.find((c) => c.modelRef === explicitModelRef);
    if (!chosen) throw new AppError(409, "model_unavailable", { ms: "Model ini tidak lagi aktif. Pilih model lain.", en: "This model is no longer active. Choose another." });
    const reason = unsuitable(chosen, needs);
    if (reason) throw new AppError(409, "model_unsuitable", REASON[reason]);
    return chosen;
  }
  const [best] = rankCandidates(candidates, needs);
  if (best) return best;
  if (!candidates.some((c) => c.hasCredential && c.tasks.includes(needs.task))) {
    throw new AppError(409, "no_provider", needs.task === "text"
      ? { ms: "Belum ada penyedia AI teks. Pentadbir boleh menambah Google Gemini dalam API Manager.", en: "No AI text provider yet. An administrator can add Google Gemini in API Manager." }
      : { ms: "Belum ada penyedia gambar. Pentadbir boleh menambah Google Gemini dalam API Manager.", en: "No image provider yet. An administrator can add Google Gemini in API Manager." });
  }
  throw new AppError(409, "no_match", {
    ms: "Tiada penyedia yang bersambung menyokong tetapan ini. Kurangkan rujukan atau tukar nisbah.",
    en: "No connected provider supports these settings. Use fewer references or another ratio.",
  });
}

export async function suggestFallback(needs: Needs): Promise<Candidate | null> {
  return rankCandidates(await loadCandidates(), needs)[0] ?? null;
}

export async function providerContext(row: ProviderRow, overrideKey?: string): Promise<ProviderContext> {
  let apiKey = overrideKey ?? null;
  if (!apiKey && row.auth_type !== "none") {
    const { data, error } = await adminClient().from("api_credentials").select("ciphertext, iv, auth_tag, key_id").eq("provider_id", row.id).maybeSingle();
    if (error) throw error;
    if (!data) throw new ProviderError("not_configured", "No API key is stored for this provider");
    apiKey = openSecret(data, row.id);
  }
  return { baseUrl: row.base_url, endpoint: row.endpoint, apiKey, authType: row.auth_type, authHeader: row.auth_header, config: row.config };
}

export type Resolved = { adapter: ProviderAdapter; ctx: ProviderContext; provider: ProviderRow; model: { id: string; model_id: string; price_amount: string | null; price_currency: string } };

/** The single place that turns a model reference into something callable. */
export async function resolveModel(modelRef: string): Promise<Resolved> {
  const { data: model, error } = await adminClient().from("provider_models").select("*, provider:api_providers(*)").eq("id", modelRef).maybeSingle();
  if (error) throw error;
  if (!model || !model.enabled || !model.provider.enabled) throw new ProviderError("not_found", "The model was removed or turned off");
  const provider = model.provider as ProviderRow;
  return { adapter: adapters[provider.adapter_type], ctx: await providerContext(provider), provider, model };
}
