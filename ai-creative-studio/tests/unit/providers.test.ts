import { describe, expect, it } from "vitest";
import { customConfigSchema, fillTemplate, readPath } from "@/lib/providers/custom/schema";
import { ProviderError } from "@/lib/providers/errors";
import { buildImageBody, readImages } from "@/lib/providers/gemini";
import { rankCandidates, unsuitable, type Candidate } from "@/lib/providers/select";
import type { ImageRequest } from "@/lib/providers/types";

const c = (x: Partial<Candidate>): Candidate => ({ providerId: "p", providerName: "P", status: "connected", hasCredential: true, modelRef: "m", modelId: "m", tasks: ["text_to_image", "image_to_image"], ratios: [], qualities: [], maxReferences: 4, maxOutputs: 4, negativePrompt: false, isDefault: false, price: null, ...x });
describe("choosing a model", () => {
  it.each([[{ hasCredential: false }, "credential"], [{ tasks: ["text"] as const }, "task"], [{ ratios: ["1:1"] }, "ratio"], [{ maxReferences: 0 }, "references"], [{ maxOutputs: 1 }, "count"]])("says why %o can't do it", (x, why) =>
    expect(unsuitable(c(x as Partial<Candidate>), { task: "image_to_image", ratio: "9:16", references: 1, count: 2 })).toBe(why));
  it("skips failed providers and those already tried", () =>
    expect(rankCandidates([c({ modelRef: "a", status: "error" }), c({ modelRef: "b" }), c({ modelRef: "c" })], { task: "text_to_image", exclude: ["b"] }).map((x) => x.modelRef)).toEqual(["c"]));
  it("puts the person's provider before the system's, and connected before untested", () =>
    expect(rankCandidates([c({ modelRef: "new", providerId: "u", status: "untested" }), c({ modelRef: "sys", providerId: "s" }), c({ modelRef: "mine", providerId: "u" })], { task: "text_to_image", preferredProviderId: "u", systemProviderId: "s" }).map((x) => x.modelRef)).toEqual(["mine", "sys", "new"]));
});

describe("Gemini", () => {
  const req: ImageRequest = { modelId: "gemini-nano-banana-3", task: "image_to_image", prompt: "a jetty", negativePrompt: "text", ratio: "9:16", quality: "high", count: 1, references: [{ bytes: Buffer.from("x"), mime: "image/png", url: "" }] };
  it("builds the request it documents", () => expect(buildImageBody(req)).toEqual({
    contents: [{ role: "user", parts: [{ text: "a jetty\n\nAvoid: text" }, { inlineData: { mimeType: "image/png", data: "eA==" } }] }],
    generationConfig: { responseModalities: ["IMAGE"], imageConfig: { aspectRatio: "9:16", imageSize: "4K" } } }));
  it("reads the picture and ignores drafts from thinking", () => expect(readImages({ candidates: [{ content: { parts: [{ thought: true, inlineData: { data: "AAAA", mimeType: "image/png" } }, { inlineData: { data: "eA==", mimeType: "image/png" } }] } }] })).toEqual([{ bytes: Buffer.from("x") }]));
  it("tells a refusal apart from an empty answer", () => {
    const kind = (r: Parameters<typeof readImages>[0]) => { try { readImages(r); } catch (e) { return (e as ProviderError).kind; } };
    expect(kind({ promptFeedback: { blockReason: "SAFETY" } })).toBe("content_policy");
    expect(kind({ candidates: [{ finishReason: "STOP" }] })).toBe("bad_response");
  });
});

describe("custom providers", () => {
  it("fills placeholders, keeps types and drops empty ones", () => expect(fillTemplate({ n: "{{count}}", p: "Make {{prompt}}", seed: "{{none}}" }, { count: 2, prompt: "a cat" })).toEqual({ n: 2, p: "Make a cat" }));
  it("reads nested lists without reaching the prototype", () => { expect(readPath({ data: [{ url: "a" }, { url: "b" }] }, "data.*.url")).toEqual(["a", "b"]); expect(readPath({}, "constructor.name")).toEqual([]); });
  it("needs somewhere to find the result", () => expect(customConfigSchema.safeParse({ request: {}, response: {}, test: { path: "/" } }).success).toBe(false));
});
