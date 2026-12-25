import { timingSafeEqual } from "node:crypto";
import { NextResponse, type NextRequest } from "next/server";
import { env } from "@/lib/env";
import { sweepJobs } from "@/lib/jobs/process";
import { adminClient } from "@/lib/supabase/admin";

export const maxDuration = 300;

export async function GET(req: NextRequest) {
  const expected = Buffer.from(`Bearer ${env.cronSecret ?? ""}`);
  const given = Buffer.from(req.headers.get("authorization") ?? "");
  if (!env.cronSecret || given.length !== expected.length || !timingSafeEqual(given, expected)) return NextResponse.json({ error: "unauthorized" }, { status: 401 });
  const db = adminClient();
  const jobs = await sweepJobs();
  const { data: stale } = await db.rpc("stale_uploads");
  const paths = ((stale ?? []) as { path: string }[]).map((s) => s.path);
  if (paths.length) await db.storage.from("media").remove(paths);
  await db.from("rate_limits").delete().lt("window_start", new Date(Date.now() - 86_400_000).toISOString());
  return NextResponse.json({ jobs, removedUploads: paths.length });
}
