import type { Bilingual } from "../errors";

export type ErrorKind =
  | "auth" | "billing" | "rate_limit" | "content_policy" | "invalid_request" | "not_found"
  | "unavailable" | "timeout" | "bad_response" | "not_configured";

export class ProviderError extends Error {
  constructor(readonly kind: ErrorKind, message: string, readonly status?: number) {
    super(message);
  }
  /** The request may well have reached the provider, so trying the same poll again is safe. */
  get transient() {
    return this.kind === "unavailable" || this.kind === "timeout" || this.kind === "rate_limit";
  }
}

export const ERROR_TEXT: Record<ErrorKind | "interrupted" | "storage", Bilingual> = {
  auth: { ms: "Penyedia menolak kunci API. Pentadbir perlu menukar kunci dalam API Manager.", en: "The provider rejected the API key. An administrator needs to replace it in API Manager." },
  billing: { ms: "Akaun penyedia kehabisan kredit atau kuota. Semak bil di laman penyedia.", en: "The provider account is out of credit or quota. Check billing on the provider's site." },
  rate_limit: { ms: "Penyedia sedang mengehadkan permintaan. Tunggu seminit dan cuba lagi.", en: "The provider is limiting requests. Wait a minute and try again." },
  content_policy: { ms: "Penyedia menolak prompt atau gambar ini di bawah dasar kandungannya. Ubah prompt dan cuba lagi.", en: "The provider refused this prompt or image under its content policy. Change the prompt and try again." },
  invalid_request: { ms: "Penyedia tidak menerima tetapan ini.", en: "The provider didn't accept these settings." },
  not_found: { ms: "Model atau endpoint ini tidak wujud di penyedia. Semak ID model dalam API Manager.", en: "The provider has no such model or endpoint. Check the model ID in API Manager." },
  unavailable: { ms: "Penyedia tidak dapat dihubungi buat masa ini.", en: "The provider can't be reached right now." },
  timeout: { ms: "Penyedia mengambil masa terlalu lama untuk menjawab.", en: "The provider took too long to answer." },
  bad_response: { ms: "Penyedia menjawab tanpa gambar atau dalam format yang tidak dijangka.", en: "The provider answered without an image or in an unexpected format." },
  not_configured: { ms: "Penyedia ini belum mempunyai kunci API.", en: "This provider has no API key yet." },
  interrupted: { ms: "Kerja terhenti selepas dihantar kepada penyedia. Jana semula jika gambar belum muncul.", en: "The job was interrupted after it was sent to the provider. Generate again if no image appears." },
  storage: { ms: "Gambar siap tetapi gagal disimpan. Semak ruang storan.", en: "The image was made but couldn't be saved. Check storage space." },
};

const POLICY = /safety|moderat|content[_ ]?polic|prohibited|blocked|nsfw|sensitive/i;
const BILLING = /insufficient|billing|payment|credit|exceeded your current quota|hard[_ ]limit/i;
const AUTH = /api[_ ]key|unauthori[sz]ed|authenticat/i;

export function classify(status: number, message: string): ErrorKind {
  if (status === 401) return "auth";
  if (status === 402) return "billing";
  if (status === 403) return BILLING.test(message) ? "billing" : POLICY.test(message) ? "content_policy" : "auth";
  if (status === 404) return "not_found";
  if (status === 408 || status === 504) return "timeout";
  if (status === 429) return BILLING.test(message) ? "billing" : "rate_limit";
  if (status >= 500) return "unavailable";
  // Google reports a bad key as 400 INVALID_ARGUMENT.
  if (AUTH.test(message) && /invalid|not valid|expired|missing/i.test(message)) return "auth";
  if (POLICY.test(message)) return "content_policy";
  return "invalid_request";
}
