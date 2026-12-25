import "server-only";
import { FormData } from "undici";
import { redact } from "../security/redact";
import { outboundFetch } from "../security/outbound";
import { classify, ProviderError } from "./errors";
import type { ProviderContext, ReferenceImage } from "./types";

export type CallOptions = {
  method?: "GET" | "POST";
  json?: unknown;
  form?: [string, string | ReferenceImage][];
  headers?: Record<string, string>;
  timeoutMs?: number;
};

export function authHeaders(ctx: ProviderContext): Record<string, string> {
  if (ctx.authType === "none") return {};
  if (!ctx.apiKey) throw new ProviderError("not_configured", "No API key is stored for this provider");
  return ctx.authType === "bearer" ? { Authorization: `Bearer ${ctx.apiKey}` } : { [ctx.authHeader || "x-api-key"]: ctx.apiKey };
}

export const join = (base: string, path: string) =>
  /^https?:\/\//i.test(path) ? path : `${base.replace(/\/$/, "")}/${path.replace(/^\//, "")}`;

function describe(body: unknown): string {
  if (typeof body === "string") return body.slice(0, 400);
  const b = body as Record<string, any> | null;
  const found = b?.error?.message ?? b?.error ?? b?.message ?? b?.detail ?? b?.title ?? b;
  return (typeof found === "string" ? found : JSON.stringify(found) ?? "").slice(0, 400);
}

/** One authenticated JSON call to a provider, with every failure turned into a ProviderError. */
export async function callProvider<T = any>(ctx: ProviderContext, path: string, options: CallOptions = {}): Promise<T> {
  const url = join(ctx.baseUrl, path);
  const headers: Record<string, string> = { Accept: "application/json", ...authHeaders(ctx), ...options.headers };
  let body: string | FormData | undefined;
  if (options.form) {
    body = new FormData();
    for (const [name, value] of options.form) {
      if (typeof value === "string") body.append(name, value);
      else body.append(name, new Blob([new Uint8Array(value.bytes)], { type: value.mime }), `${name.replace(/\W/g, "")}.${value.mime.split("/")[1]}`);
    }
  } else if (options.json !== undefined) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(options.json);
  }

  let status: number;
  let text: string;
  try {
    const response = await outboundFetch(url, {
      method: options.method ?? (body ? "POST" : "GET"),
      headers, body, signal: AbortSignal.timeout(options.timeoutMs ?? 240_000),
    });
    status = response.status;
    text = await response.text();
  } catch (error) {
    const e = error as Error & { cause?: { code?: string; message?: string } };
    if (e.name === "TimeoutError" || e.name === "AbortError") throw new ProviderError("timeout", "The request timed out");
    throw new ProviderError("unavailable", redact(e.cause?.message ?? e.message, [ctx.apiKey]));
  }

  let parsed: unknown = text;
  try { parsed = JSON.parse(text); } catch { /* error pages are often HTML */ }
  if (status >= 300) {
    const message = redact(status < 400 ? "Unexpected redirect" : describe(parsed), [ctx.apiKey]);
    throw new ProviderError(status < 400 ? "bad_response" : classify(status, message), message, status);
  }
  if (typeof parsed === "string") throw new ProviderError("bad_response", "The provider did not return JSON", status);
  return parsed as T;
}

/** Runs one probe and reports what it proved. Reaching the server proves the endpoint even when the key fails. */
export async function probe(run: () => Promise<unknown>) {
  try {
    await run();
    return { ok: true as const };
  } catch (error) {
    const e = error instanceof ProviderError ? error : new ProviderError("unavailable", (error as Error).message);
    return { ok: false as const, error: e, reached: e.status !== undefined };
  }
}
