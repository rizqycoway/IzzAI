import { route } from "@/lib/http/route";
import { getProvider, testProvider } from "@/lib/providers/admin";
export const maxDuration = 120;
export const POST = route({ access: "admin", limit: [30, 60, "provider-test"] }, async ({ params }) => testProvider(await getProvider(params.id)));
