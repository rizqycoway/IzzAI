import "server-only";
import { ProviderError } from "../errors";
import { callProvider } from "../http";
import { runConnectionTest } from "../test-connection";
import type { ImageOutcome, ProviderAdapter, ProviderContext } from "../types";

const RATIOS = ["9:16", "16:9", "1:1", "4:5"];
const RESOLUTION = { draft: "1k", standard: "2k", high: "4k" } as const;
type FluxTask = { id: string; pollingUrl: string; sample?: string };

/** Polling URLs come from a response, and the key is sent to them, so they must stay with BFL. */
export function isTrustedPollingUrl(url: string, baseUrl: string): boolean {
  try {
    const { protocol, hostname, origin } = new URL(url);
    return origin === new URL(baseUrl).origin || (protocol === "https:" && (hostname === "bfl.ai" || hostname.endsWith(".bfl.ai")));
  } catch { return false; }
}

async function pollTask(ctx: ProviderContext, task: FluxTask): Promise<FluxTask> {
  if (task.sample) return task;
  if (!isTrustedPollingUrl(task.pollingUrl, ctx.baseUrl)) throw new ProviderError("bad_response", "Untrusted polling URL");
  const r = await callProvider<{ status?: string; state?: string; result?: { sample?: string }; details?: unknown }>(ctx, task.pollingUrl, { timeoutMs: 30_000 });
  const status = r.status ?? r.state ?? "";
  if (/moderated/i.test(status)) throw new ProviderError("content_policy", status);
  if (["Error", "Failed", "Task not found"].includes(status)) throw new ProviderError("bad_response", `${status} ${typeof r.details === "string" ? r.details : ""}`.trim());
  if (status !== "Ready") return task;
  if (!r.result?.sample) throw new ProviderError("bad_response", "Ready without an image");
  return { ...task, sample: r.result.sample };
}

export const flux: ProviderAdapter = {
  type: "flux",
  label: "FLUX (Black Forest Labs)",
  baseUrl: "https://api.bfl.ai/v1",
  authType: "header",
  authHeader: "x-key",
  docsUrl: "https://docs.bfl.ai/flux_3_1/flux31_image_overview",
  pricingUrl: "https://bfl.ai/pricing",
  keyUrl: "https://dashboard.bfl.ai",
  categories: ["image_generation", "image_editing"],
  models: [
    { modelId: "flux-3.1-image", label: "FLUX 3.1 Image", tasks: ["text_to_image", "image_to_image"], ratios: RATIOS, qualities: ["draft", "standard", "high"], maxReferences: 10, maxOutputs: 4, isDefault: true },
    { modelId: "flux-3-image-klein", label: "FLUX 3 Image Klein", tasks: ["text_to_image", "image_to_image"], ratios: RATIOS, qualities: ["draft", "standard", "high"], maxReferences: 10, maxOutputs: 4 },
  ],

  testConnection: (ctx, modelIds) => runConnectionTest({
    auth: () => callProvider(ctx, "credits", { timeoutMs: 20_000 }),
    modelIds,
  }),

  async generateImage(ctx, req) {
    const body = {
      prompt: req.negativePrompt ? `${req.prompt}\n\nAvoid: ${req.negativePrompt}` : req.prompt,
      ...(req.ratio ? { aspect_ratio: req.ratio } : {}),
      ...(req.references.length ? { images: req.references.map((r) => r.bytes.toString("base64")) } : {}),
      resolution: RESOLUTION[req.quality],
    };
    const submitted = await Promise.allSettled(Array.from({ length: req.count }, () =>
      callProvider<{ id: string; polling_url: string; cost?: number }>(ctx, encodeURIComponent(req.modelId), { json: body, timeoutMs: 60_000 })));
    const accepted = submitted.flatMap((r) => (r.status === "fulfilled" ? [r.value] : []));
    if (!accepted.length) throw (submitted[0] as PromiseRejectedResult).reason;
    return {
      state: "pending",
      ref: { tasks: accepted.map((s) => ({ id: s.id, pollingUrl: s.polling_url })), cost: accepted.every((s) => typeof s.cost === "number") ? accepted.reduce((sum, s) => sum + s.cost!, 0) : null },
      pollAfterMs: 2000,
    };
  },

  async pollImage(ctx, ref): Promise<ImageOutcome> {
    const results = await Promise.allSettled((ref.tasks as FluxTask[]).map((t) => pollTask(ctx, t)));
    const failures = results.flatMap((r) => (r.status === "rejected" ? [r.reason as ProviderError] : []));
    const retry = failures.find((f) => f.transient);
    if (retry) throw retry;
    const alive = results.flatMap((r) => (r.status === "fulfilled" ? [r.value] : []));
    if (!alive.length) throw failures[0];
    if (alive.some((t) => !t.sample)) return { state: "pending", ref, pollAfterMs: 2000 };
    return {
      state: "done",
      images: alive.map((t) => ({ url: t.sample! })),
      cost: typeof ref.cost === "number" ? { amount: ref.cost, unit: "BFL credits" } : undefined,
      warnings: failures.map((f) => f.message),
    };
  },
};
