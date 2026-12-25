import "server-only";
import { NextResponse, type NextRequest } from "next/server";
import { z } from "zod";
import { requireAdmin, requireUser, type Profile } from "../auth";
import { env } from "../env";
import { AppError } from "../errors";
import { redact } from "../security/redact";
import { rateLimit } from "../security/rate-limit";

type Access = "public" | "user" | "admin";
type Context<A extends Access, S extends z.ZodType> = {
  req: NextRequest;
  body: z.infer<S>;
  params: Record<string, string>;
  user: A extends "public" ? null : Profile;
};

/**
 * Wraps every API route: origin check, authorisation, rate limit, validation and error shape.
 * A route that needs a role says so here, so the check can't be forgotten inside the handler.
 */
export function route<A extends Access, S extends z.ZodType = z.ZodUndefined>(
  options: { access: A; body?: S; limit?: [hits: number, seconds: number, bucket: string] },
  handler: (ctx: Context<A, S>) => Promise<unknown>,
) {
  return async (req: NextRequest, segment: { params: Promise<Record<string, string>> }) => {
    try {
      if (req.method !== "GET" && req.headers.get("origin") !== new URL(env.appUrl).origin) {
        throw new AppError(403, "bad_origin", {
          ms: "Permintaan ditolak kerana ia datang dari alamat lain. Semak APP_URL.",
          en: "Request refused because it came from another address. Check APP_URL.",
        });
      }
      const user = options.access === "public" ? null : options.access === "admin" ? await requireAdmin() : await requireUser();
      if (options.limit) {
        const [hits, seconds, bucket] = options.limit;
        const who = user?.id ?? req.headers.get("x-forwarded-for")?.split(",")[0].trim() ?? "unknown";
        await rateLimit(`${bucket}:${who}`, hits, seconds);
      }
      let body: unknown;
      if (options.body) {
        const parsed = options.body.safeParse(await req.json().catch(() => null));
        if (!parsed.success) {
          const issue = parsed.error.issues[0];
          const field = issue?.path.join(".") || "body";
          throw new AppError(400, "invalid", {
            ms: `Semak medan "${field}": nilainya tidak sah.`,
            en: `Check the "${field}" field: ${issue?.message ?? "invalid value"}.`,
          }, { field });
        }
        body = parsed.data;
      }
      const result = await handler({ req, body, params: await segment.params, user } as Context<A, S>);
      if (result instanceof Response) return result;
      return NextResponse.json(result ?? { ok: true }, { headers: { "Cache-Control": "no-store" } });
    } catch (error) {
      if (error instanceof AppError) {
        return NextResponse.json({ error: { code: error.code, text: error.text, ...error.extra } }, { status: error.status });
      }
      const detail = error instanceof Error ? error.message : JSON.stringify(error);
      console.error(`[api] ${req.method} ${req.nextUrl.pathname}: ${redact(detail ?? "unknown")}`);
      return NextResponse.json({
        error: { code: "internal", text: { ms: "Pelayan menghadapi masalah. Cuba lagi sebentar lagi.", en: "The server ran into a problem. Try again shortly." } },
      }, { status: 500 });
    }
  };
}

/** Unwraps a Supabase result or throws. */
export function must<T>(result: { data: T; error: unknown }): NonNullable<T> {
  // No visible row (PGRST116), or a link to something this person doesn't own (23503).
  const missing = ["PGRST116", "23503"].includes((result.error as { code?: string } | null)?.code ?? "");
  if (result.error && !missing) throw result.error;
  if (missing || result.data === null || result.data === undefined) throw new AppError(404, "not_found", { ms: "Item ini tidak dijumpai.", en: "This item wasn't found." });
  return result.data;
}
