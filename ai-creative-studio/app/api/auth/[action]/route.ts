import { createHash } from "node:crypto";
import { z } from "zod";
import { requireUser } from "@/lib/auth";
import { env } from "@/lib/env";
import { AppError, notFound } from "@/lib/errors";
import { must, route } from "@/lib/http/route";
import { rateLimit } from "@/lib/security/rate-limit";
import { adminClient } from "@/lib/supabase/admin";
import { userClient } from "@/lib/supabase/server";

const body = z.object({ email: z.email().max(254).optional(), password: z.string().max(200).optional(), displayName: z.string().trim().max(80).optional() });
const weak = () => new AppError(400, "weak_password", { ms: "Kata laluan perlu sekurang-kurangnya 8 aksara.", en: "The password needs at least 8 characters." });

export const POST = route({ access: "public", body, limit: [30, 300, "auth"] }, async ({ params, body }) => {
  const db = await userClient();
  const email = body.email?.toLowerCase();
  // Also limited per address, so one account can't be attacked from many places.
  if (email) await rateLimit(`auth-email:${createHash("sha256").update(email).digest("hex").slice(0, 24)}`, 10, 300);

  switch (params.action) {
    case "login": {
      const { error } = await db.auth.signInWithPassword({ email: email ?? "", password: body.password ?? "" });
      if (error?.code === "email_not_confirmed") throw new AppError(403, "unconfirmed", { ms: "Sahkan e-mel anda dahulu. Buka pautan yang kami hantar.", en: "Confirm your email first. Open the link we sent." });
      if (error?.code === "user_banned") throw new AppError(403, "suspended", { ms: "Akaun ini digantung. Hubungi pentadbir.", en: "This account is suspended. Contact an administrator." });
      if (error) throw new AppError(401, "bad_login", { ms: "E-mel atau kata laluan tidak sepadan.", en: "The email or password doesn't match." });
      return { ok: true };
    }
    case "signup": {
      if (!email) throw notFound();
      if ((body.password ?? "").length < 8) throw weak();
      const settings = must(await adminClient().from("system_settings").select("signups_open").single());
      if (!settings.signups_open) throw new AppError(403, "closed", { ms: "Pendaftaran ditutup buat masa ini.", en: "Sign-ups are closed for now." });
      const { data, error } = await db.auth.signUp({
        email, password: body.password!, options: { data: { display_name: body.displayName ?? "" }, emailRedirectTo: `${env.appUrl}/auth/callback` },
      });
      if (error?.code === "weak_password") throw weak();
      if (error && error.code !== "user_already_exists") throw error;
      // Same answer for a new and an existing address, so the form can't be used to look people up.
      return { signedIn: !!data.session };
    }
    case "logout":
      await db.auth.signOut();
      return { ok: true };
    case "forgot":
      if (!email) throw notFound();
      await db.auth.resetPasswordForEmail(email, { redirectTo: `${env.appUrl}/auth/callback?next=/reset-password` });
      return { ok: true };
    case "password": {
      await requireUser();
      if ((body.password ?? "").length < 8) throw weak();
      const { error } = await db.auth.updateUser({ password: body.password! });
      if (error?.code === "same_password") throw new AppError(400, "same_password", { ms: "Pilih kata laluan yang berbeza daripada yang lama.", en: "Choose a password different from the old one." });
      if (error?.code === "weak_password") throw weak();
      if (error) throw error;
      return { ok: true };
    }
    default: throw notFound();
  }
});
