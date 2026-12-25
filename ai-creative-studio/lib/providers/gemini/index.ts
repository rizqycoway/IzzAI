import "server-only";
import { ProviderError } from "../errors";
import { callProvider } from "../http";
import { runConnectionTest } from "../test-connection";
import type { ImageRequest, OutputImage, ProviderAdapter } from "../types";

type GenerateResponse = {
  candidates?: { finishReason?: string; finishMessage?: string; content?: { parts?: { text?: string; thought?: boolean; inlineData?: { data: string; mimeType: string } }[] } }[];
  promptFeedback?: { blockReason?: string };
};

const RATIOS = ["9:16", "16:9", "1:1", "4:5"];
const SIZE = { draft: "1K", standard: "2K", high: "4K" } as const;
const modelPath = (id: string) => `models/${id.replace(/^models\//, "").split("/").map(encodeURIComponent).join("/")}`;

export function buildImageBody(req: ImageRequest) {
  const text = req.negativePrompt ? `${req.prompt}\n\nAvoid: ${req.negativePrompt}` : req.prompt;
  const imageConfig = {
    ...(req.ratio ? { aspectRatio: req.ratio } : {}),
    // The 2.5 generation has a fixed output size and rejects imageSize.
    ...(req.modelId.includes("2.5") ? {} : { imageSize: SIZE[req.quality] }),
  };
  return {
    contents: [{
      role: "user",
      parts: [{ text }, ...req.references.map((r) => ({ inlineData: { mimeType: r.mime, data: r.bytes.toString("base64") } }))],
    }],
    generationConfig: { responseModalities: ["IMAGE"], ...(Object.keys(imageConfig).length ? { imageConfig } : {}) },
  };
}

export function readImages(response: GenerateResponse): OutputImage[] {
  const candidate = response.candidates?.[0];
  const images = (candidate?.content?.parts ?? [])
    .filter((p) => !p.thought && p.inlineData?.mimeType.startsWith("image/"))
    .map((p) => ({ bytes: Buffer.from(p.inlineData!.data, "base64") }));
  if (images.length) return images;
  const reason = response.promptFeedback?.blockReason ?? candidate?.finishReason ?? "";
  if (/SAFETY|PROHIBITED|BLOCK|RECITATION|SPII/i.test(reason)) throw new ProviderError("content_policy", candidate?.finishMessage ?? `Blocked: ${reason}`);
  throw new ProviderError("bad_response", candidate?.finishMessage ?? `No image returned (${reason || "no reason given"})`);
}

export const gemini: ProviderAdapter = {
  type: "gemini",
  label: "Google Gemini",
  baseUrl: "https://generativelanguage.googleapis.com/v1beta",
  authType: "header",
  authHeader: "x-goog-api-key",
  docsUrl: "https://ai.google.dev/gemini-api/docs/image-generation",
  pricingUrl: "https://ai.google.dev/gemini-api/docs/pricing",
  keyUrl: "https://aistudio.google.com/apikey",
  categories: ["image_generation", "image_editing", "text_generation"],
  models: [
    { modelId: "gemini-nano-banana-3", label: "Nano Banana 3", tasks: ["text_to_image", "image_to_image"], ratios: RATIOS, qualities: ["draft", "standard", "high"], maxReferences: 8, maxOutputs: 4, isDefault: true },
    { modelId: "gemini-nano-banana-2.1", label: "Nano Banana 2.1", tasks: ["text_to_image", "image_to_image"], ratios: RATIOS, qualities: ["draft", "standard", "high"], maxReferences: 8, maxOutputs: 4 },
    { modelId: "gemini-3-pro-image", label: "Gemini 3 Pro Image", tasks: ["text_to_image", "image_to_image"], ratios: RATIOS, qualities: ["draft", "standard", "high"], maxReferences: 14, maxOutputs: 4 },
    { modelId: "gemini-3.8-flash", label: "Gemini 3.8 Flash", tasks: ["text"], isDefault: true },
  ],

  testConnection: (ctx, modelIds) => runConnectionTest({
    auth: () => callProvider(ctx, "models?pageSize=1", { timeoutMs: 20_000 }),
    model: (id) => callProvider(ctx, modelPath(id), { timeoutMs: 20_000 }),
    modelIds,
  }),

  async listModels(ctx) {
    const { models = [] } = await callProvider<{ models?: { name: string; displayName?: string; supportedGenerationMethods?: string[] }[] }>(ctx, "models?pageSize=1000", { timeoutMs: 20_000 });
    return models
      .filter((m) => m.supportedGenerationMethods?.includes("generateContent"))
      .map((m) => ({ id: m.name.replace("models/", ""), label: m.displayName ?? m.name }));
  },

  async generateImage(ctx, req) {
    // One image per request, so several images are several requests; keep whichever succeed.
    const body = buildImageBody(req);
    const results = await Promise.allSettled(Array.from({ length: req.count }, async () =>
      readImages(await callProvider<GenerateResponse>(ctx, `${modelPath(req.modelId)}:generateContent`, { json: body }))));
    const images = results.flatMap((r) => (r.status === "fulfilled" ? r.value.slice(0, 1) : []));
    const failed = results.filter((r) => r.status === "rejected");
    if (!images.length) throw failed[0].reason;
    return { state: "done", images, warnings: failed.length ? [`${failed.length}/${req.count}: ${(failed[0].reason as Error).message}`] : [] };
  },

  async generateText(ctx, req) {
    const response = await callProvider<GenerateResponse>(ctx, `${modelPath(req.modelId)}:generateContent`, {
      json: {
        systemInstruction: { parts: [{ text: req.system }] },
        contents: [{ role: "user", parts: [{ text: req.prompt }] }],
        generationConfig: req.json ? { responseMimeType: "application/json" } : {},
      },
      timeoutMs: 120_000,
    });
    const text = response.candidates?.[0]?.content?.parts?.filter((p) => !p.thought).map((p) => p.text ?? "").join("");
    if (!text) throw new ProviderError(response.promptFeedback?.blockReason ? "content_policy" : "bad_response", "No text returned");
    return text;
  },
};
