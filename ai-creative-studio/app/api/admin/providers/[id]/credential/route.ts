import { z } from "zod";
import { AppError } from "@/lib/errors";
import { route } from "@/lib/http/route";
import { apiKeySchema, getProvider, storeCredential, testProvider } from "@/lib/providers/admin";
import { adminClient } from "@/lib/supabase/admin";
export const maxDuration = 120;

/** Rotation: the new key is tried first, and the old one is only replaced once the new one works. */
export const PUT = route({ access: "admin", body: z.object({ api_key: apiKeySchema }), limit: [20, 60, "provider-key"] }, async ({ params, user, body }) => {
  const row = await getProvider(params.id);
  const test = await testProvider(row, body.api_key);
  const accepted = test.ok || test.checks.some((c) => c.name === "auth" && c.state === "passed");
  if (!accepted) {
    throw new AppError(422, "key_rejected", {
      ms: `Kunci baharu tidak disimpan. ${test.message.ms}`, en: `The new key was not saved. ${test.message.en}`,
    }, { checks: test.checks });
  }
  await storeCredential(row.id, body.api_key, user.id);
  return testProvider(row);
});

export const DELETE = route({ access: "admin" }, async ({ params }) => {
  const db = adminClient();
  const { error } = await db.from("api_credentials").delete().eq("provider_id", params.id);
  if (error) throw error;
  await db.from("api_providers").update({ status: "untested" }).eq("id", params.id);
});
