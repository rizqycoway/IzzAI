import "server-only";
import { probe } from "./http";
import type { ConnectionTest } from "./types";

/**
 * Shared shape for connection tests: one call that needs a valid key, then one per model.
 * `authorised` lets a provider without a free endpoint say which errors still prove the key.
 */
export async function runConnectionTest(options: {
  auth: () => Promise<unknown>;
  authNote?: string;
  model?: (id: string) => Promise<unknown>;
  modelIds: string[];
  provesKey?: (error: { kind: string; status?: number }) => boolean;
}): Promise<ConnectionTest> {
  const auth = await probe(options.auth);
  if (!auth.ok && !options.provesKey?.(auth.error)) {
    return {
      ok: false,
      errorKind: auth.error.kind,
      checks: [
        { name: "endpoint", state: auth.reached && auth.error.kind !== "not_found" ? "passed" : "failed", detail: auth.reached ? undefined : auth.error.message },
        { name: "auth", state: auth.error.kind === "auth" || auth.error.kind === "not_configured" ? "failed" : "skipped", detail: auth.error.message },
      ],
    };
  }
  const checks: ConnectionTest["checks"] = [{ name: "endpoint", state: "passed" }, { name: "auth", state: "passed", detail: options.authNote }];
  let errorKind: ConnectionTest["errorKind"];
  for (const id of options.modelIds) {
    if (!options.model) {
      checks.push({ name: "model", state: "skipped", detail: id });
      continue;
    }
    const result = await probe(() => options.model!(id));
    checks.push({ name: "model", state: result.ok ? "passed" : "failed", detail: result.ok ? id : `${id}: ${result.error.message}` });
    if (!result.ok) errorKind ??= result.error.kind;
  }
  return { ok: !errorKind, checks, errorKind };
}
