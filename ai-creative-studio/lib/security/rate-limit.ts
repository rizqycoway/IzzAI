import "server-only";
import { AppError } from "../errors";
import { adminClient } from "../supabase/admin";

export async function rateLimit(bucket: string, limit: number, windowSeconds: number) {
  const { data, error } = await adminClient().rpc("hit_rate_limit", { p_bucket: bucket, p_limit: limit, p_window_seconds: windowSeconds });
  if (error) throw error;
  if (!data) {
    throw new AppError(429, "rate_limited", {
      ms: "Terlalu banyak permintaan. Tunggu sebentar, kemudian cuba lagi.",
      en: "Too many requests. Wait a moment, then try again.",
    });
  }
}
