import "server-only";
import { ProviderError } from "../errors";
import { callProvider, join } from "../http";
import { runConnectionTest } from "../test-connection";
import type { ImageOutcome, ImageRequest, ProviderAdapter } from "../types";

type InputSchema = Record<string, { type?: string; enum?: unknown[]; allOf?: { $ref?: string }[]; maximum?: number }>;
type Prediction = { id: string; status: string; output?: unknown; error?: unknown; urls: { get: string } };

const parse = (id: string) => {
  const [name, version] = id.split(":");
  if (!/^[\w.-]+\/[\w.-]+$/.test(name)) throw new ProviderError("not_found", "Replicate model IDs look like owner/name");
  return { name, version };
};

/** Every Replicate model names its inputs differently, so read the model's own schema instead of guessing. */
export function buildInput(schema: InputSchema, req: ImageRequest): { input: Record<string, unknown>; warnings: string[] } {
  const input: Record<string, unknown> = { prompt: req.prompt };
  const warnings: string[] = [];
  const has = (name: string) => name in schema;
  if (req.negativePrompt) {
    if (has("negative_prompt")) input.negative_prompt = req.negativePrompt;
    else input.prompt = `${req.prompt}\n\nAvoid: ${req.negativePrompt}`;
  }
  if (req.ratio) {
    if (has("aspect_ratio")) input.aspect_ratio = req.ratio;
    else warnings.push("This model has no aspect ratio setting");
  }
  const urls = req.references.map((r) => r.url);
  if (urls.length) {
    const list = ["input_images", "image_input", "images", "reference_images"].find((n) => schema[n]?.type === "array");
    const single = ["input_image", "image", "image_prompt", "init_image"].find((n) => has(n) && schema[n]?.type !== "array");
    if (list) input[list] = urls;
    else if (single) {
      input[single] = urls[0];
      urls.slice(1).forEach((url, i) => { if (has(`${single}_${i + 2}`)) input[`${single}_${i + 2}`] = url; });
    } else throw new ProviderError("invalid_request", "This model does not accept a reference image");
  }
  const count = ["num_outputs", "number_of_images", "num_images"].find(has);
  if (count) input[count] = req.count;
  else if (req.count > 1) warnings.push("This model returns one image per request");
  return { input, warnings };
}

function read(prediction: Prediction, warnings: string[]): ImageOutcome {
  if (prediction.status === "succeeded") {
    const images = [prediction.output].flat().filter((u): u is string => typeof u === "string" && u.startsWith("http")).map((url) => ({ url }));
    if (!images.length) throw new ProviderError("bad_response", "The prediction succeeded without an image");
    return { state: "done", images, warnings };
  }
  if (["failed", "canceled", "aborted"].includes(prediction.status)) {
    const message = String(prediction.error ?? prediction.status).slice(0, 300);
    throw new ProviderError(/nsfw|sensitive|safety|flagged/i.test(message) ? "content_policy" : "bad_response", message);
  }
  return { state: "pending", ref: { getUrl: prediction.urls.get, warnings }, pollAfterMs: 2000 };
}

export const replicate: ProviderAdapter = {
  type: "replicate",
  label: "Replicate",
  baseUrl: "https://api.replicate.com/v1",
  authType: "bearer",
  docsUrl: "https://replicate.com/docs/reference/http",
  pricingUrl: "https://replicate.com/pricing",
  keyUrl: "https://replicate.com/account/api-tokens",
  categories: ["image_generation", "image_editing"],
  models: [
    { modelId: "black-forest-labs/flux-2-pro", label: "FLUX.2 [pro]", tasks: ["text_to_image", "image_to_image"], ratios: ["9:16", "16:9", "1:1", "4:5"], maxReferences: 8, maxOutputs: 1, isDefault: true },
    { modelId: "black-forest-labs/flux-schnell", label: "FLUX schnell", tasks: ["text_to_image"], ratios: ["9:16", "16:9", "1:1", "4:5"], maxOutputs: 4 },
  ],

  testConnection: (ctx, modelIds) => runConnectionTest({
    auth: () => callProvider(ctx, "account", { timeoutMs: 20_000 }),
    model: async (id) => callProvider(ctx, `models/${parse(id).name}`, { timeoutMs: 20_000 }),
    modelIds,
  }),

  async generateImage(ctx, req) {
    const { name, version } = parse(req.modelId);
    const model = await callProvider<any>(ctx, `models/${name}`, { timeoutMs: 20_000 });
    const schema: InputSchema = model.latest_version?.openapi_schema?.components?.schemas?.Input?.properties ?? {};
    const { input, warnings } = buildInput(schema, req);
    const prediction = await callProvider<Prediction>(ctx, version ? "predictions" : `models/${name}/predictions`, {
      json: version ? { version, input } : { input }, timeoutMs: 60_000,
    });
    return read(prediction, warnings);
  },

  async pollImage(ctx, ref) {
    const url = join(ctx.baseUrl, String(ref.getUrl));
    if (new URL(url).origin !== new URL(ctx.baseUrl).origin) throw new ProviderError("bad_response", "Untrusted polling URL");
    return read(await callProvider<Prediction>(ctx, url, { timeoutMs: 30_000 }), (ref.warnings as string[]) ?? []);
  },
};
