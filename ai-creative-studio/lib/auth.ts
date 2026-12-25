import "server-only";
import { AppError } from "./errors";
import { userClient } from "./supabase/server";

export type Profile = {
  id: string; email: string; display_name: string; role: "user" | "admin"; is_suspended: boolean;
  daily_image_quota: number | null; language: "ms" | "en"; default_provider_id: string | null;
  default_ratio: string; default_style: string; default_quality: "draft" | "standard" | "high"; auto_fallback: boolean;
};

export async function currentProfile(): Promise<Profile | null> {
  const db = await userClient();
  // getUser asks the auth server, so a revoked session is refused.
  const { data } = await db.auth.getUser();
  if (!data.user) return null;
  const { data: profile, error } = await db.from("profiles").select("*").eq("id", data.user.id).maybeSingle();
  if (error) throw error;
  return profile as Profile | null;
}

export async function requireUser(): Promise<Profile> {
  const profile = await currentProfile();
  if (!profile) throw new AppError(401, "signed_out", { ms: "Sesi anda telah tamat. Log masuk semula.", en: "Your session has ended. Log in again." });
  if (profile.is_suspended) throw new AppError(403, "suspended", { ms: "Akaun ini digantung. Hubungi pentadbir.", en: "This account is suspended. Contact an administrator." });
  return profile;
}

export async function requireAdmin(): Promise<Profile> {
  const profile = await requireUser();
  if (profile.role !== "admin") throw new AppError(403, "forbidden", { ms: "Bahagian ini untuk pentadbir sahaja.", en: "This area is for administrators only." });
  return profile;
}
