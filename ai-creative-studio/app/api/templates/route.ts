import { z } from "zod";
import { route, must } from "@/lib/http/route";
import { userClient } from "@/lib/supabase/server";
export const GET = route({ access: "user" }, async () => must(await (await userClient()).from("prompt_templates").select("*").order("created_at", { ascending: false }).limit(100)));
export const POST = route({
  access: "user", body: z.object({ name: z.string().trim().min(1).max(120), prompt: z.string().trim().min(1).max(8000), negative_prompt: z.string().max(2000).default(""), category: z.string().max(40).default(""), style: z.string().max(40).default("") }),
}, async ({ body }) => must(await (await userClient()).from("prompt_templates").insert(body).select().single()));
