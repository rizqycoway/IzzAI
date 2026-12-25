import "server-only";
import { must } from "../http/route";
import { ingestImage, nextVersion, readFile, signUrls, type Asset } from "../media";
import { ERROR_TEXT, ProviderError } from "../providers/errors";
import { resolveModel, suggestFallback, type Resolved } from "../providers/router";
import type { ImageOutcome, ReferenceImage } from "../providers/types";
import { downloadPublicFile } from "../security/outbound";
import { redact } from "../security/redact";
import { adminClient } from "../supabase/admin";
import { needsOf, type JobParams } from "./create";

type Job = {
  id: string; user_id: string; status: string; model_ref: string | null; tried_model_refs: string[]; image_count: number; params: JobParams;
  project_id: string | null; scene_id: string | null; character_id: string | null; generation_id: string | null;
  external_ref: Record<string, unknown> | null; lease_token: string; submitted_at: string | null; created_at: string;
};

/** Longer than any single provider call, so a lease never expires under a live worker. */
const LEASE_SECONDS = 290;
/** How long one invocation keeps polling before handing over to the next. */
const POLL_BUDGET_MS = 50_000;
const GIVE_UP_MS = 20 * 60_000;
const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

/** Writes only while this worker still holds the job, so a cancelled or taken-over job is left alone. */
async function update(job: Job, patch: Record<string, unknown>): Promise<boolean> {
  const { data, error } = await adminClient().from("generation_jobs").update(patch)
    .eq("id", job.id).eq("lease_token", job.lease_token).eq("status", "processing").select("id");
  if (error) throw error;
  return data.length > 0;
}

async function loadReferences(job: Job): Promise<ReferenceImage[]> {
  const ids = job.params.referenceIds;
  if (!ids.length) return [];
  const assets = must(await adminClient().from("media_assets").select("*").eq("user_id", job.user_id).in("id", ids)) as Asset[];
  const urls = await signUrls(assets.map((a) => a.storage_path), 1800);
  const ordered = ids.map((id) => assets.find((a) => a.id === id));
  if (ordered.some((a) => !a)) throw new ProviderError("invalid_request", "A reference image was deleted");
  return Promise.all(ordered.map(async (a) => ({ bytes: await readFile(a!.storage_path), mime: a!.mime_type, url: urls.get(a!.storage_path)! })));
}

export async function processJob(jobId: string): Promise<void> {
  const { data, error } = await adminClient().rpc("claim_job", { p_job: jobId, p_lease_seconds: LEASE_SECONDS });
  if (error) throw error;
  const job = (data as Job[])[0];
  if (!job) return; // finished, cancelled, not due yet, or another worker has it

  const started = Date.now();
  let resolved: Resolved | null = null;
  try {
    // Sent, but the answer was lost with the worker. Sending again could charge twice.
    if (job.submitted_at && !job.external_ref) return await fail(job, null, "interrupted", "Worker stopped after submission");
    if (!job.model_ref) throw new ProviderError("not_found", "The model was removed");
    resolved = await resolveModel(job.model_ref);
    const { adapter, ctx, provider, model } = resolved;
    if (!adapter.generateImage) throw new ProviderError("invalid_request", "This provider can't generate images");

    let outcome: ImageOutcome;
    if (job.external_ref) {
      outcome = { state: "pending", ref: job.external_ref, pollAfterMs: 0 };
    } else {
      const references = await loadReferences(job);
      const generation = must(await adminClient().from("image_generations").insert({
        job_id: job.id, user_id: job.user_id, provider_id: provider.id, provider_name: provider.name, model_id: model.model_id,
        prompt: job.params.prompt, negative_prompt: job.params.negativePrompt, ratio: job.params.ratio, quality: job.params.quality, images_requested: job.image_count,
      }).select("id").single());
      job.generation_id = generation.id;
      if (!(await update(job, { submitted_at: new Date().toISOString(), generation_id: generation.id }))) return;
      outcome = await adapter.generateImage(ctx, {
        modelId: model.model_id, task: job.params.task, prompt: job.params.prompt, negativePrompt: job.params.negativePrompt || undefined,
        ratio: job.params.ratio, quality: job.params.quality, count: job.image_count, references,
      });
      if (outcome.state === "pending" && !(await update(job, { external_ref: outcome.ref }))) return;
    }

    while (outcome.state === "pending") {
      if (Date.now() - new Date(job.created_at).getTime() > GIVE_UP_MS) throw new ProviderError("timeout", "Gave up after 20 minutes");
      if (Date.now() - started > POLL_BUDGET_MS) {
        await update(job, { external_ref: outcome.ref, lease_until: null, next_poll_at: new Date(Date.now() + outcome.pollAfterMs).toISOString() });
        return;
      }
      await sleep(outcome.pollAfterMs);
      const waiting: ImageOutcome = outcome;
      outcome = await adapter.pollImage!(ctx, waiting.ref).catch((e) => {
        // The job is still running at the provider, so a failed look at it is not a failed job.
        if (e instanceof ProviderError && e.transient) return { ...waiting, pollAfterMs: 5000 };
        throw e;
      });
    }
    await complete(job, resolved, outcome, Date.now() - started);
  } catch (e) {
    const err = e instanceof ProviderError ? e : new ProviderError("unavailable", (e as Error).message ?? "Unknown error");
    if (!(e instanceof ProviderError)) console.error(`[jobs] ${job.id}: ${redact(err.message)}`);
    await fail(job, resolved, err.kind, redact(err.message, [resolved?.ctx.apiKey]), Date.now() - started);
  }
}

async function complete(job: Job, { provider, model }: Resolved, outcome: Extract<ImageOutcome, { state: "done" }>, latency: number) {
  const db = adminClient();
  const source = job.params.sourceId
    ? (await db.from("media_assets").select("*").eq("id", job.params.sourceId).eq("user_id", job.user_id).maybeSingle()).data as Asset | null
    : null;
  const outputs = outcome.images.slice(0, job.image_count);
  const saved: Asset[] = [];
  let problem: Error | null = null;
  // One at a time: 4K images are large, and edits need consecutive version numbers.
  for (const output of outputs) {
    try {
      const bytes = "bytes" in output ? output.bytes : await downloadPublicFile(output.url, 60 * 1024 * 1024);
      saved.push(await ingestImage(bytes, {
        user_id: job.user_id, source: source ? "edited" : "generated", title: source?.title || job.params.title, prompt: job.params.prompt,
        project_id: job.project_id ?? source?.project_id ?? null, character_id: job.character_id ?? null, generation_id: job.generation_id,
        provider_name: provider.name, model_id: model.model_id, ...(source ? await nextVersion(source) : {}),
      }));
    } catch (e) { problem = e as Error; }
  }

  const price = model.price_amount === null ? null : Number(model.price_amount) * outcome.images.length;
  const cost = outcome.cost ?? (price === null ? null : { amount: price, unit: model.price_currency });
  await db.from("usage_logs").insert({
    user_id: job.user_id, provider_id: provider.id, provider_name: provider.name, model_id: model.model_id, operation: "image",
    succeeded: saved.length > 0, images: saved.length, cost_amount: cost?.amount ?? null, cost_unit: cost?.unit ?? null, latency_ms: latency,
    error_code: saved.length ? null : "storage", error_message: saved.length ? null : redact(problem?.message ?? "").slice(0, 400),
  });
  const finished = new Date().toISOString();
  await db.from("image_generations").update({
    status: saved.length ? "succeeded" : "failed", images_returned: saved.length, cost_amount: cost?.amount ?? null, cost_unit: cost?.unit ?? null,
    warnings: outcome.warnings ?? [], error_code: saved.length ? null : "storage", finished_at: finished,
  }).eq("id", job.generation_id);

  if (!saved.length) {
    console.error(`[jobs] ${job.id}: could not store result: ${redact(problem?.message ?? "")}`);
    await update(job, { status: "failed", error_code: "storage", error_message: "Could not store the result", finished_at: finished });
    return;
  }
  // The work is paid for, so images are kept in the gallery even if the job was cancelled meanwhile.
  if (await update(job, { status: "succeeded", finished_at: finished })) {
    if (job.scene_id) await db.from("scenes").update({ image_asset_id: saved[0].id }).eq("id", job.scene_id).eq("user_id", job.user_id);
    if (job.character_id) await db.from("characters").update({ cover_asset_id: saved[0].id }).eq("id", job.character_id).eq("user_id", job.user_id).is("cover_asset_id", null);
  }
}

async function fail(job: Job, resolved: Resolved | null, code: keyof typeof ERROR_TEXT, message: string, latency = 0) {
  const db = adminClient();
  const finished = new Date().toISOString();
  const detail = message.slice(0, 400);
  if (job.generation_id) {
    await db.from("image_generations").update({ status: "failed", error_code: code, error_message: detail, finished_at: finished }).eq("id", job.generation_id);
  }
  if (resolved) {
    await db.from("usage_logs").insert({
      user_id: job.user_id, provider_id: resolved.provider.id, provider_name: resolved.provider.name, model_id: resolved.model.model_id,
      operation: "image", succeeded: false, latency_ms: latency, error_code: code, error_message: detail,
    });
    if (code === "auth") await db.from("api_providers").update({ status: "error" }).eq("id", resolved.provider.id);
  }

  // A content refusal is about the request, not the provider, so it is never shopped around.
  // An interrupted job may already have produced (and charged for) images.
  if (code !== "content_policy" && code !== "interrupted" && job.model_ref) {
    const tried = [...job.tried_model_refs, job.model_ref];
    const next = await suggestFallback({ ...needsOf(job.params, job.image_count), exclude: tried });
    if (next) {
      const profile = must(await db.from("profiles").select("auto_fallback").eq("id", job.user_id).single());
      const failure = { error_code: code, error_message: detail, tried_model_refs: tried };
      if (profile.auto_fallback) {
        const switched = await update(job, {
          ...failure, status: "queued", model_ref: next.modelRef, provider_id: next.providerId, submitted_at: null, external_ref: null,
          generation_id: null, lease_until: null, next_poll_at: null,
        });
        if (switched) await processJob(job.id);
      } else {
        await update(job, { ...failure, status: "awaiting_approval", fallback_model_ref: next.modelRef, lease_until: null });
      }
      return;
    }
  }
  await update(job, { status: "failed", error_code: code, error_message: detail, finished_at: finished });
}

/** For cron: picks up jobs whose worker vanished and polls due ones nobody is watching. */
export async function sweepJobs(): Promise<number> {
  const now = new Date().toISOString();
  const jobs = must(await adminClient().from("generation_jobs").select("id").in("status", ["queued", "processing"])
    .or(`lease_until.is.null,lease_until.lt.${now}`).order("created_at").limit(20));
  await Promise.allSettled(jobs.map((j) => processJob(j.id)));
  return jobs.length;
}
