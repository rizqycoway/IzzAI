/** Removes secrets from text that will be stored, logged or shown. */
export function redact(text: string, secrets: (string | null | undefined)[] = []): string {
  let out = text;
  for (const secret of secrets) if (secret && secret.length >= 6) out = out.split(secret).join("[redacted]");
  return out
    .replace(/\b(sk|r8|pk|rk)[-_][A-Za-z0-9_-]{8,}/g, "[redacted]")
    .replace(/\bAIza[0-9A-Za-z_-]{20,}/g, "[redacted]")
    .replace(/\bBearer\s+[A-Za-z0-9._~+/=-]{8,}/gi, "Bearer [redacted]")
    .replace(/([?&](?:key|token|api_key|apikey|signature|sig)=)[^&\s"']+/gi, "$1[redacted]");
}
