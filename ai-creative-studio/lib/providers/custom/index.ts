import "server-only";
import { ProviderError } from "../errors";
import { callProvider, join } from "../http";
import { runConnectionTest } from "../test-connection";
import type { ImageOutcome, ProviderAdapter, ProviderContext } from "../types";
import { customConfigSchema, fillTemplate, readPath, type CustomConfig } from "./schema";

function load(ctx: ProviderContext): CustomConfig {
  const parsed = customConfigSchema.safeParse(ctx.config);
  if (!parsed.success) throw new ProviderError("invalid_request", `Custom configuration: ${parsed.error.issues[0].path.join(".")} ${parsed.error.issues[0].message}`);
  return parsed.data;
}

function ownUrl(ctx: ProviderContext, path: string): string {
  const url = join(ctx.baseUrl, path);
  if (new URL(url).origin !== new URL(ctx.baseUrl).origin) throw new ProviderError("invalid_request", "The path must stay on the provider's own host");
  return url;
}

function readOutput(config: CustomConfig, body: unknown): ImageOutcome {
  const found = config.response.image ? readPath(body, config.response.image).flat().filter((v): v is string => typeof v === "string") : [];
  if (!found.length) throw new ProviderError("bad_response", `Nothing found at ${config.response.image}`);
  return {
    state: "done",
    images: found.map((v) => (config.response.encoding === "url" ? { url: v } : { bytes: Buffer.from(v.replace(/^data:[^,]+,/, ""), "base64") })),
  };
}

export const custom: ProviderAdapter = {
  type: "custom",
  label: "Custom",
  baseUrl: "",
  authType: "bearer",
  docsUrl: "",
  categories: ["image_generation"],
  models: [],

  async testConnection(ctx, modelIds) {
    const config = load(ctx);
    return runConnectionTest({ auth: () => callProvider(ctx, ownUrl(ctx, config.test.path), { timeoutMs: 20_000 }), modelIds });
  },

  async generateImage(ctx, req) {
    const config = load(ctx);
    const editing = req.references.length > 0;
    if (editing && !config.editRequest) throw new ProviderError("invalid_request", "This custom provider has no edit request configured");
    const [width, height] = (req.ratio ?? "1:1").split(":").map(Number);
    const scale = 1024 / Math.min(width, height);
    const values = {
      prompt: req.prompt, negative_prompt: req.negativePrompt, model: req.modelId, count: req.count,
      ratio: req.ratio ?? undefined, quality: req.quality,
      width: Math.round((width * scale) / 16) * 16, height: Math.round((height * scale) / 16) * 16,
      image_url: req.references[0]?.url, image_urls: editing ? req.references.map((r) => r.url) : undefined,
      image_base64: req.references[0]?.bytes.toString("base64"),
    };
    const endpoint = (editing && config.editEndpoint) || ctx.endpoint || "";
    const body = await callProvider(ctx, ownUrl(ctx, String(fillTemplate(endpoint, { model: encodeURIComponent(req.modelId) }))), {
      json: fillTemplate(editing ? config.editRequest : config.request, values),
    });
    if (!config.poll) return readOutput(config, body);
    const id = readPath(body, config.poll.idPath)[0];
    if (id === undefined) throw new ProviderError("bad_response", `No job id at ${config.poll.idPath}`);
    return { state: "pending", ref: { id: String(id) }, pollAfterMs: 3000 };
  },

  async pollImage(ctx, ref) {
    const config = load(ctx);
    const poll = config.poll!;
    const body = await callProvider(ctx, ownUrl(ctx, String(fillTemplate(poll.url, { id: encodeURIComponent(String(ref.id)) }))), { timeoutMs: 30_000 });
    const status = String(readPath(body, poll.statusPath)[0] ?? "");
    if (poll.success.includes(status)) return readOutput(config, body);
    if (poll.failure.includes(status)) throw new ProviderError("bad_response", `The provider reported: ${status}`);
    return { state: "pending", ref, pollAfterMs: 3000 };
  },

  async generateText(ctx, req) {
    const config = load(ctx);
    if (!config.response.text) throw new ProviderError("invalid_request", "This custom provider has no text response configured");
    const body = await callProvider(ctx, ownUrl(ctx, ctx.endpoint ?? ""), {
      json: fillTemplate(config.request, { prompt: req.prompt, system: req.system, model: req.modelId }), timeoutMs: 120_000,
    });
    const text = readPath(body, config.response.text)[0];
    if (typeof text !== "string") throw new ProviderError("bad_response", `No text at ${config.response.text}`);
    return text;
  },
};
