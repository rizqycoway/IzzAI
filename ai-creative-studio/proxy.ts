import { createServerClient } from "@supabase/ssr";
import { NextResponse, type NextRequest } from "next/server";

const PUBLIC = ["/login", "/signup", "/forgot-password", "/auth/callback", "/setup"];

/** Refreshes the session cookie and turns signed-out visitors away. Each route still checks for itself. */
export async function proxy(request: NextRequest) {
  const { SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY, APP_URL } = process.env;
  const path = request.nextUrl.pathname;
  const go = (to: string) => NextResponse.redirect(new URL(to, request.url));
  if (!SUPABASE_URL || !SUPABASE_PUBLISHABLE_KEY || !APP_URL) return path === "/setup" ? NextResponse.next() : go("/setup");

  let response = NextResponse.next({ request });
  const supabase = createServerClient(SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY, {
    cookieOptions: { httpOnly: true, sameSite: "lax", secure: APP_URL.startsWith("https://"), path: "/" },
    cookies: {
      getAll: () => request.cookies.getAll(),
      setAll: (list) => {
        for (const { name, value } of list) request.cookies.set(name, value);
        response = NextResponse.next({ request });
        for (const { name, value, options } of list) response.cookies.set(name, value, options);
      },
    },
  });
  const { data } = await supabase.auth.getUser();
  if (path.startsWith("/api/")) return response;
  if (!data.user && !PUBLIC.includes(path)) return go("/login");
  if (data.user && ["/", "/login", "/signup"].includes(path)) return go("/dashboard");
  return response;
}

export const config = { matcher: ["/((?!_next/static|_next/image|favicon|icon|api/cron).*)"] };
