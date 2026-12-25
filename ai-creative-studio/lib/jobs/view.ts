import "server-only";
import { must } from "../http/route";
import { viewAssets, type Asset, type AssetView } from "../media";
import { ERROR_TEXT } from "../providers/errors";
import { adminClient } from "../supabase/admin";
import { userClient } from "../supabase/server";
import type { Bilingual } from "../errors";

export type JobView = {
  id: string; status: "queued" | "processing" | "awaiting_approval" | "succeeded" | "failed" | "cancelled";
  createdAt: string; finishedAt: string | null; prompt: string; ratio: string | null; count: number; sceneId: string | null; projectId: string | null;
  provider: string | null; model: string | null; autoSelected: boolean; cost: { amount: number; unit: string } | null; warnings: string[];
  error: { text: Bilingual; detail: string | null } | null; fallback: { provider: string; model: string } | null; images: AssetView[];
};

export async function viewJobs(filter: { ids?: string[]; limit?: number; active?: boolean; projectId?: string }): Promise<JobView[]> {
  const db = await userClient();
  let query = db.from("generation_jobs").select("*").order("created_at", { ascending: false }).limit(filter.limit ?? 20);
  if (filter.ids) query = query.in("id", filter.ids);
  if (filter.active) query = query.in("status", ["queued", "processing", "awaiting_approval"]);
  if (filter.projectId) query = query.eq("project_id", filter.projectId);
  const jobs = must(await query) as any[];
  if (!jobs.length) return [];

  const generationIds = jobs.map((j) => j.generation_id).filter(Boolean);
  const [generations, assets, models] = await Promise.all([
    generationIds.length ? db.from("image_generations").select("*").in("id", generationIds) : { data: [], error: null },
    generationIds.length ? db.from("media_assets").select("*").in("generation_id", generationIds).order("created_at") : { data: [], error: null },
    // Provider tables are admin-only; expose just the names.
    adminClient().from("provider_models").select("id, model_id, label, provider:api_providers(name)")
      .in("id", jobs.flatMap((j) => [j.model_ref, j.fallback_model_ref]).filter(Boolean)),
  ]);
  const rows = must(assets as { data: Asset[]; error: unknown });
  const views = await viewAssets(rows);
  const name = (ref: string | null) => {
    const m = (models.data as any[] | null)?.find((x) => x.id === ref);
    return m ? { provider: m.provider.name as string, model: (m.label || m.model_id) as string } : null;
  };
  return jobs.map((j) => {
    const g = (generations.data as any[]).find((x) => x.id === j.generation_id);
    const current = name(j.model_ref);
    return {
      id: j.id, status: j.status, createdAt: j.created_at, finishedAt: j.finished_at, prompt: j.params.prompt, ratio: j.params.ratio, count: j.image_count,
      sceneId: j.scene_id, projectId: j.project_id, provider: g?.provider_name ?? current?.provider ?? null, model: current?.model ?? g?.model_id ?? null,
      autoSelected: j.params.autoSelected, cost: g?.cost_amount != null ? { amount: Number(g.cost_amount), unit: g.cost_unit } : null, warnings: g?.warnings ?? [],
      error: ["failed", "awaiting_approval"].includes(j.status) && j.error_code
        ? { text: ERROR_TEXT[j.error_code as keyof typeof ERROR_TEXT] ?? ERROR_TEXT.unavailable, detail: j.error_message } : null,
      fallback: j.status === "awaiting_approval" ? name(j.fallback_model_ref) : null,
      images: j.status === "succeeded" ? views.filter((_, i) => (rows[i] as any).generation_id === j.generation_id) : [],
    };
  });
}
