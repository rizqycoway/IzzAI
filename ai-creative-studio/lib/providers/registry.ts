import "server-only";
import { custom } from "./custom";
import { flux } from "./flux";
import { gemini } from "./gemini";
import { ideogram } from "./ideogram";
import { openai } from "./openai";
import { recraft } from "./recraft";
import { replicate } from "./replicate";
import type { AdapterType, ProviderAdapter } from "./types";

export const adapters: Record<AdapterType, ProviderAdapter> = { gemini, openai, replicate, flux, ideogram, recraft, custom };

/** The parts of each adapter that the Add API form needs. */
export const presets = Object.values(adapters).map(({ type, label, baseUrl, authType, authHeader, docsUrl, pricingUrl, keyUrl, categories, models }) =>
  ({ type, label, baseUrl, authType, authHeader: authHeader ?? null, docsUrl, pricingUrl: pricingUrl ?? null, keyUrl: keyUrl ?? null, categories, models }));
export type Preset = (typeof presets)[number];
