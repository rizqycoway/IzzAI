import { z } from "zod";

const path = z.string().max(200).regex(/^[A-Za-z0-9_$-]+(\.[A-Za-z0-9_$-]+)*$/, "use dots, for example data.0.url");

/** How a custom provider's requests and responses are shaped. Validated when saved and again when used. */
export const customConfigSchema = z.object({
  request: z.record(z.string(), z.unknown()).describe("JSON body with {{prompt}}, {{model}} and similar placeholders"),
  /** Used instead of `request` when the job carries a reference image. */
  editRequest: z.record(z.string(), z.unknown()).optional(),
  editEndpoint: z.string().max(300).optional(),
  response: z.object({
    /** Path to one image, or to a list when it contains "*": data.*.url */
    image: z.string().max(200).regex(/^[A-Za-z0-9_$*-]+(\.[A-Za-z0-9_$*-]+)*$/, "use dots, for example data.*.url").optional(),
    encoding: z.enum(["url", "base64"]).default("url"),
    text: path.optional(),
  }),
  poll: z.object({
    idPath: path,
    /** {{id}} is replaced by the job id. Must stay on the provider's own host. */
    url: z.string().max(300),
    statusPath: path,
    success: z.array(z.string()).min(1),
    failure: z.array(z.string()).default([]),
  }).optional(),
  test: z.object({ path: z.string().max(300) }),
}).refine((c) => c.response.image || c.response.text, { message: "set response.image or response.text", path: ["response"] });

export type CustomConfig = z.infer<typeof customConfigSchema>;

export function readPath(value: unknown, dotted: string): unknown[] {
  return dotted.split(".").reduce<unknown[]>((current, key) => current.flatMap((v) => {
    if (v === null || typeof v !== "object") return [];
    if (key === "*") return Array.isArray(v) ? v : [];
    const next = Object.hasOwn(v, key) ? (v as Record<string, unknown>)[key] : undefined;
    return next === undefined || next === null ? [] : [next];
  }), [value]);
}

/** Fills placeholders. A string that is only a placeholder keeps the value's type; empty values drop the key. */
export function fillTemplate(node: unknown, values: Record<string, unknown>): unknown {
  if (typeof node === "string") {
    const whole = /^\{\{(\w+)\}\}$/.exec(node);
    if (whole) return values[whole[1]];
    return node.replace(/\{\{(\w+)\}\}/g, (_, name: string) => String(values[name] ?? ""));
  }
  if (Array.isArray(node)) return node.map((n) => fillTemplate(n, values)).filter((n) => n !== undefined);
  if (node && typeof node === "object") {
    return Object.fromEntries(Object.entries(node).map(([k, v]) => [k, fillTemplate(v, values)]).filter(([, v]) => v !== undefined));
  }
  return node;
}
