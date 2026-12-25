import { z } from "zod";
import { route } from "@/lib/http/route";
import { assist } from "@/lib/prompt/assist";
import { RATIOS } from "@/lib/providers/types";

export const maxDuration = 150;
export const POST = route({
  access: "user", limit: [20, 60, "assist"],
  body: z.object({
    action: z.enum(["ideas", "titles", "enhance", "story"]), idea: z.string().trim().max(8000).default(""), category: z.string().max(40).default("cinematic"),
    style: z.string().max(40).default("cinematic"), ratio: z.enum(RATIOS).default("9:16"), sceneCount: z.number().int().min(1).max(20).default(6), language: z.enum(["ms", "en"]).default("ms"),
  }),
}, ({ user, body }) => assist(user, body));
