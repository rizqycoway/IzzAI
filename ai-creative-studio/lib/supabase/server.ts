import "server-only";
import { createServerClient } from "@supabase/ssr";
import { cookies } from "next/headers";
import { env } from "../env";

/** Acts as the signed-in person: every query goes through row level security. */
export async function userClient() {
  const store = await cookies();
  return createServerClient(env.supabaseUrl, env.supabasePublishableKey, {
    cookieOptions: { httpOnly: true, sameSite: "lax", secure: env.appUrl.startsWith("https://"), path: "/" },
    cookies: {
      getAll: () => store.getAll(),
      setAll: (list) => {
        try {
          for (const { name, value, options } of list) store.set(name, value, options);
        } catch {
          // Server components can't write cookies; proxy.ts refreshes the session instead.
        }
      },
    },
  });
}
