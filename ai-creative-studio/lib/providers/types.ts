import type { ErrorKind } from "./errors";

export const RATIOS = ["9:16", "16:9", "1:1", "4:5"] as const;
export const QUALITIES = ["draft", "standard", "high"] as const;
export type Quality = (typeof QUALITIES)[number];
export type ImageTask = "text_to_image" | "image_to_image";
export type Task = ImageTask | "text";
export const ADAPTER_TYPES = ["gemini", "openai", "replicate", "flux", "ideogram", "recraft", "custom"] as const;
export type AdapterType = (typeof ADAPTER_TYPES)[number];
export const CATEGORIES = ["image_generation", "image_editing", "text_generation"] as const;

/** Everything an adapter may use to reach its provider. Lives only for the length of one call. */
export type ProviderContext = {
  baseUrl: string;
  endpoint: string | null;
  apiKey: string | null;
  authType: "bearer" | "header" | "none";
  authHeader: string | null;
  config: Record<string, unknown>;
};

export type ReferenceImage = { bytes: Buffer; mime: string; url: string };

export type ImageRequest = {
  modelId: string;
  task: ImageTask;
  prompt: string;
  negativePrompt?: string;
  /** null: let the provider choose, or keep the shape of the source image. */
  ratio: string | null;
  quality: Quality;
  count: number;
  /** For an edit, the first reference is the image being edited. */
  references: ReferenceImage[];
};

export type OutputImage = { bytes: Buffer } | { url: string };
/** What the provider itself reported, in its own unit. Never estimated here. */
export type ReportedCost = { amount: number; unit: string };

export type ImageOutcome =
  | { state: "done"; images: OutputImage[]; cost?: ReportedCost; warnings?: string[] }
  | { state: "pending"; ref: Record<string, unknown>; pollAfterMs: number };

export type TextRequest = { modelId: string; system: string; prompt: string; json: boolean };

export type ConnectionTest = {
  ok: boolean;
  /** Each check that really ran, in order. "skipped" means the provider offers no way to check. */
  checks: { name: "auth" | "endpoint" | "model"; state: "passed" | "failed" | "skipped"; detail?: string }[];
  errorKind?: ErrorKind;
};

export type ModelPreset = {
  modelId: string; label: string; tasks: Task[]; ratios?: string[]; qualities?: Quality[];
  maxReferences?: number; maxOutputs?: number; negativePrompt?: boolean; isDefault?: boolean;
};

/** The contract every provider implements. Add a provider by writing one of these and registering it. */
export interface ProviderAdapter {
  type: AdapterType;
  label: string;
  baseUrl: string;
  authType: ProviderContext["authType"];
  authHeader?: string;
  docsUrl: string;
  pricingUrl?: string;
  keyUrl?: string;
  categories: (typeof CATEGORIES)[number][];
  models: ModelPreset[];
  testConnection(ctx: ProviderContext, modelIds: string[]): Promise<ConnectionTest>;
  listModels?(ctx: ProviderContext): Promise<{ id: string; label: string }[]>;
  generateImage?(ctx: ProviderContext, req: ImageRequest): Promise<ImageOutcome>;
  pollImage?(ctx: ProviderContext, ref: Record<string, unknown>): Promise<ImageOutcome>;
  generateText?(ctx: ProviderContext, req: TextRequest): Promise<string>;
}
