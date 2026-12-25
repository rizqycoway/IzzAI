import { cookies } from "next/headers";
import { z } from "zod";
import { must, route } from "@/lib/http/route";
import { QUALITIES, RATIOS } from "@/lib/providers/types";
import { userClient } from "@/lib/supabase/server";

export const GET = route({ access: "user" }, async ({ user }) => user);

const body = z.object({
  display_name: z.string().trim().max(80), language: z.enum(["ms", "en"]), default_provider_id: z.uuid().nullable(),
  default_ratio: z.enum(RATIOS), default_style: z.string().max(40), default_quality: z.enum(QUALITIES), auto_fallback: z.boolean(),
}).partial();

export const PATCH = route({ access: "user", body }, async ({ user, body }) => {
  const profile = must(await (await userClient()).from("profiles").update(body).eq("id", user.id).select().single());
  if (body.language) (await cookies()).set("locale", body.language, { path: "/", maxAge: 31536000, sameSite: "lax" });
  return profile;
});
