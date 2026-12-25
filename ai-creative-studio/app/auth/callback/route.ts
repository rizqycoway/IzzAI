import { NextResponse, type NextRequest } from "next/server";
import { env } from "@/lib/env";
import { userClient } from "@/lib/supabase/server";

export async function GET(req: NextRequest) {
  const code = req.nextUrl.searchParams.get("code");
  const next = req.nextUrl.searchParams.get("next") === "/reset-password" ? "/reset-password" : "/dashboard";
  if (code) {
    const { error } = await (await userClient()).auth.exchangeCodeForSession(code);
    if (!error) return NextResponse.redirect(`${env.appUrl}${next}`);
  }
  return NextResponse.redirect(`${env.appUrl}/login?notice=link`);
}
