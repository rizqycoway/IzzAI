import { z } from "zod";
import { RATIOS } from "./providers/types";

const line = (max: number) => z.string().trim().max(max);
export const projectSchema = z.object({
  title: line(160).min(1), description: line(4000).default(""), category: line(40).default("cinematic"), style: line(40).default("cinematic"), ratio: z.enum(RATIOS).default("9:16"),
});
export const characterSchema = z.object({
  name: line(120).min(1), description: line(1000).default(""), face: line(600).default(""), hair: line(600).default(""), clothing: line(600).default(""),
  accessories: line(600).default(""), age: line(120).default(""), style: line(40).default("cinematic"), personality: line(600).default(""),
  cover_asset_id: z.uuid().nullable().optional(),
});
export const sceneSchema = z.object({
  title: line(160), description: line(2000), background: line(1000), image_prompt: line(6000), negative_prompt: line(2000), camera_angle: line(80), lighting: line(80),
  narration: line(2000), reference_asset_ids: z.array(z.uuid()).max(8), image_asset_id: z.uuid().nullable(), character_ids: z.array(z.uuid()).max(6),
}).partial();
export type SceneInput = z.infer<typeof sceneSchema>;
