import type { Quality, Task } from "./types";

export type Candidate = {
  providerId: string; providerName: string; status: "untested" | "connected" | "error"; hasCredential: boolean;
  modelRef: string; modelId: string; tasks: Task[]; ratios: string[]; qualities: string[];
  maxReferences: number; maxOutputs: number; negativePrompt: boolean; isDefault: boolean;
  price: { amount: number; currency: string } | null;
};

export type Needs = {
  task: Task; ratio?: string | null; references?: number; count?: number; quality?: Quality; negativePrompt?: boolean;
  preferredProviderId?: string | null; systemProviderId?: string | null; exclude?: string[];
};

export type Rejection = "task" | "ratio" | "references" | "count" | "credential" | "excluded" | "disconnected";

/** Why a model can't do this job, or null when it can. */
export function unsuitable(c: Candidate, needs: Needs): Rejection | null {
  if (needs.exclude?.includes(c.modelRef)) return "excluded";
  if (!c.hasCredential) return "credential";
  if (!c.tasks.includes(needs.task)) return "task";
  // An empty list means the admin hasn't declared limits, so let the provider decide.
  if (needs.ratio && c.ratios.length && !c.ratios.includes(needs.ratio)) return "ratio";
  if ((needs.references ?? 0) > c.maxReferences) return "references";
  if ((needs.count ?? 1) > c.maxOutputs) return "count";
  return null;
}

/** Ranks the models that can do the job, best first. Pure, so the choice is testable and explainable. */
export function rankCandidates(all: Candidate[], needs: Needs): Candidate[] {
  const able = all.filter((c) => c.status !== "error" && !unsuitable(c, needs));
  const cheapest: Record<string, number> = {};
  for (const { price } of able) if (price) cheapest[price.currency] = Math.min(cheapest[price.currency] ?? Infinity, price.amount);
  const score = (c: Candidate) =>
    (c.status === "connected" ? 100 : 0) +
    (c.providerId === needs.preferredProviderId ? 40 : 0) +
    (c.providerId === needs.systemProviderId ? 20 : 0) +
    (needs.quality && c.qualities.includes(needs.quality) ? 4 : 0) +
    (needs.negativePrompt && c.negativePrompt ? 3 : 0) +
    (c.price && c.price.amount === cheapest[c.price.currency] ? 2 : 0) +
    (c.isDefault ? 5 : 0);
  return able.map((c, i) => ({ c, i, s: score(c) })).sort((a, b) => b.s - a.s || a.i - b.i).map((x) => x.c);
}
