import { route } from "@/lib/http/route";
import { loadCandidates } from "@/lib/providers/router";

/** What the generator needs to know about models. No URLs, credentials or configuration. */
export const GET = route({ access: "user" }, async () => (await loadCandidates()).filter((c) => c.hasCredential));
