import "server-only";
import { ProviderError } from "../errors";
import { callProvider } from "../http";
import { runConnectionTest } from "../test-connection";
import type { ProviderAdapter } from "../types";

const RATIOS = ["9:16", "16:9", "1:1", "4:5"];

export const recraft: ProviderAdapter = {
  type: "recraft",
  label: "Recraft",
  baseUrl: "https://external.api.recraft.ai/v1",
  authType: "bearer",
  docsUrl: "https://www.recraft.ai/docs/api-reference/endpoints",
  pricingUrl: "https://www.recraft.ai/docs/api-reference/pricing",
  keyUrl: "https://www.recraft.ai/profile/api",
  categories: ["image_generation", "image_editing"],
  models: [
    { modelId: "recraftv4_1", label: "Recraft V4.1", tasks: ["text_to_image", "image_to_image"], ratios: RATIOS, maxReferences: 1, maxOutputs: 4, isDefault: true },
    { modelId: "recraftv3", label: "Recraft V3", tasks: ["text_to_image", "image_to_image"], ratios: RATIOS, maxReferences: 1, maxOutputs: 4, negativePrompt: true },
  ],

  testConnection: (ctx, modelIds) => runConnectionTest({
    auth: () => callProvider(ctx, "users/me", { timeoutMs: 20_000 }),
    modelIds,
  }),

  async generateImage(ctx, req) {
    // Only V2 and V3 have a negative prompt field; V4 takes it as part of the prompt.
    const native = /v[23]$/.test(req.modelId);
    const fields: Record<string, string | number> = {
      model: req.modelId, n: req.count, response_format: "b64_json",
      prompt: req.negativePrompt && !native ? `${req.prompt}\n\nAvoid: ${req.negativePrompt}` : req.prompt,
    };
    if (req.negativePrompt && native) fields.negative_prompt = req.negativePrompt;
    const source = req.references[0];
    if (!source && req.ratio) fields.size = req.ratio;
    const response = source
      ? await callProvider<any>(ctx, "images/imageToImage", { form: [["image", source], ["strength", "0.5"], ...Object.entries(fields).map(([k, v]) => [k, String(v)] as [string, string])] })
      : await callProvider<any>(ctx, "images/generations", { json: fields });
    const images = (response.data ?? []).flatMap((d: { b64_json?: string; url?: string }) =>
      d.b64_json ? [{ bytes: Buffer.from(d.b64_json, "base64") }] : d.url ? [{ url: d.url }] : []);
    if (!images.length) throw new ProviderError("bad_response", "No image returned");
    return {
      state: "done", images,
      cost: typeof response.credits === "number" ? { amount: response.credits, unit: "Recraft credits" } : undefined,
      warnings: source && req.ratio ? ["Recraft keeps the shape of the source image"] : [],
    };
  },
};
