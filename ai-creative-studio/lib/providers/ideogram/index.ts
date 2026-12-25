import "server-only";
import { ProviderError } from "../errors";
import { callProvider } from "../http";
import { runConnectionTest } from "../test-connection";
import type { ProviderAdapter, ReferenceImage } from "../types";

const SPEED = { draft: "TURBO", standard: "DEFAULT", high: "QUALITY" } as const;

export const ideogram: ProviderAdapter = {
  type: "ideogram",
  label: "Ideogram",
  baseUrl: "https://api.ideogram.ai/v1",
  authType: "header",
  authHeader: "Api-Key",
  docsUrl: "https://developer.ideogram.ai/api-reference/api-reference/generate-v3",
  pricingUrl: "https://ideogram.ai/features/api-pricing",
  keyUrl: "https://developer.ideogram.ai/ideogram-api/api-setup",
  categories: ["image_generation", "image_editing"],
  models: [
    { modelId: "ideogram-v3", label: "Ideogram 3.0", tasks: ["text_to_image", "image_to_image"], ratios: ["9:16", "16:9", "1:1", "4:5"], qualities: ["draft", "standard", "high"], maxReferences: 1, maxOutputs: 4, negativePrompt: true, isDefault: true },
  ],

  // Ideogram has no free "who am I" call. An empty request is refused before any image is made,
  // and which refusal comes back tells whether the key was accepted.
  testConnection: (ctx, modelIds) => runConnectionTest({
    auth: () => callProvider(ctx, "ideogram-v3/generate", { form: [["rendering_speed", "TURBO"]], timeoutMs: 20_000 }),
    provesKey: (e) => e.status === 400 || e.status === 422,
    authNote: "Checked with an empty request that creates no image",
    modelIds,
  }),

  async generateImage(ctx, req) {
    const source = req.references[0];
    const form: [string, string | ReferenceImage][] = [["prompt", req.prompt], ["num_images", String(req.count)], ["rendering_speed", SPEED[req.quality]]];
    if (req.ratio) form.push(["aspect_ratio", req.ratio.replace(":", "x")]);
    if (req.negativePrompt) form.push(["negative_prompt", req.negativePrompt]);
    if (source) form.push(["image", source], ["image_weight", "60"]);
    const { data } = await callProvider<{ data?: { url?: string | null; is_image_safe?: boolean }[] }>(ctx, `${encodeURIComponent(req.modelId)}/${source ? "remix" : "generate"}`, { form });
    const images = (data ?? []).filter((d) => d.url).map((d) => ({ url: d.url! }));
    if (!images.length) {
      throw data?.some((d) => d.is_image_safe === false)
        ? new ProviderError("content_policy", "The image failed Ideogram's safety check")
        : new ProviderError("bad_response", "No image returned");
    }
    return { state: "done", images };
  },
};
