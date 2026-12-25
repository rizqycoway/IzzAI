import "server-only";
import { ProviderError } from "../errors";
import { callProvider, type CallOptions } from "../http";
import { runConnectionTest } from "../test-connection";
import type { ProviderAdapter } from "../types";

const RATIOS = ["9:16", "16:9", "1:1", "4:5"];
// Exact ratios on edges that are multiples of 16, as the API requires.
const SIZES: Record<string, string> = { "9:16": "1008x1792", "16:9": "1792x1008", "1:1": "1024x1024", "4:5": "1024x1280" };
const QUALITY = { draft: "low", standard: "medium", high: "high" } as const;

export const openai: ProviderAdapter = {
  type: "openai",
  label: "OpenAI",
  baseUrl: "https://api.openai.com/v1",
  authType: "bearer",
  docsUrl: "https://developers.openai.com/api/docs/guides/image-generation",
  pricingUrl: "https://openai.com/api/pricing/",
  keyUrl: "https://platform.openai.com/api-keys",
  categories: ["image_generation", "image_editing", "text_generation"],
  models: [
    { modelId: "gpt-image-2.6-flare", label: "GPT Image 2.6 Flare", tasks: ["text_to_image", "image_to_image"], ratios: RATIOS, qualities: ["draft", "standard", "high"], maxReferences: 10, maxOutputs: 4, isDefault: true },
    { modelId: "gpt-image-2.6-sunburst", label: "GPT Image 2.6 Sunburst", tasks: ["text_to_image", "image_to_image"], ratios: RATIOS, qualities: ["draft", "standard", "high"], maxReferences: 10, maxOutputs: 4 },
    { modelId: "gpt-6-luna", label: "GPT-6 Luna", tasks: ["text"], isDefault: true },
  ],

  testConnection: (ctx, modelIds) => runConnectionTest({
    auth: () => callProvider(ctx, "models", { timeoutMs: 20_000 }),
    model: (id) => callProvider(ctx, `models/${encodeURIComponent(id)}`, { timeoutMs: 20_000 }),
    modelIds,
  }),

  async listModels(ctx) {
    const { data } = await callProvider<{ data: { id: string }[] }>(ctx, "models", { timeoutMs: 20_000 });
    return data.map((m) => ({ id: m.id, label: m.id })).sort((a, b) => a.id.localeCompare(b.id));
  },

  async generateImage(ctx, req) {
    const prompt = req.negativePrompt ? `${req.prompt}\n\nAvoid: ${req.negativePrompt}` : req.prompt;
    const fields = { model: req.modelId, prompt, n: req.count, size: (req.ratio && SIZES[req.ratio]) || "auto", quality: QUALITY[req.quality] };
    const call: CallOptions = req.references.length
      ? { form: [...Object.entries(fields).map(([k, v]) => [k, String(v)] as [string, string]), ...req.references.map((r) => ["image[]", r] as ["image[]", typeof r])] }
      : { json: fields };
    const { data } = await callProvider<{ data?: { b64_json?: string }[] }>(ctx, req.references.length ? "images/edits" : "images/generations", call);
    const images = (data ?? []).filter((d) => d.b64_json).map((d) => ({ bytes: Buffer.from(d.b64_json!, "base64") }));
    if (!images.length) throw new ProviderError("bad_response", "No image returned");
    return { state: "done", images };
  },

  async generateText(ctx, req) {
    const { choices } = await callProvider<{ choices?: { message?: { content?: string; refusal?: string } }[] }>(ctx, "chat/completions", {
      json: {
        model: req.modelId,
        messages: [{ role: "system", content: req.system }, { role: "user", content: req.prompt }],
        ...(req.json ? { response_format: { type: "json_object" } } : {}),
      },
      timeoutMs: 120_000,
    });
    const message = choices?.[0]?.message;
    if (!message?.content) throw new ProviderError(message?.refusal ? "content_policy" : "bad_response", message?.refusal ?? "No text returned");
    return message.content;
  },
};
