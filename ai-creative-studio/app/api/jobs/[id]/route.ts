import { after } from "next/server";
import { z } from "zod";
import { AppError, notFound } from "@/lib/errors";
import { route, must } from "@/lib/http/route";
import { processJob } from "@/lib/jobs/process";
import { adminClient } from "@/lib/supabase/admin";

export const maxDuration = 300;

export const POST = route({ access: "user", body: z.object({ action: z.enum(["cancel", "approve_fallback", "decline_fallback"]) }) }, async ({ params, user, body }) => {
  const db = adminClient();
  const { data: job } = await db.from("generation_jobs").select("id, status, fallback_model_ref, error_code").eq("id", params.id).eq("user_id", user.id).maybeSingle();
  if (!job) throw notFound();
  const change = async (from: string[], patch: Record<string, unknown>) => {
    const rows = must(await db.from("generation_jobs").update(patch).eq("id", job.id).in("status", from).select("id"));
    if (!rows.length) throw new AppError(409, "job_moved_on", { ms: "Kerja ini sudah berubah status. Muat semula halaman.", en: "This job has already moved on. Reload the page." });
  };
  const now = new Date().toISOString();
  if (body.action === "cancel") await change(["queued", "processing"], { status: "cancelled", finished_at: now });
  if (body.action === "decline_fallback") await change(["awaiting_approval"], { status: "failed", finished_at: now });
  if (body.action === "approve_fallback") {
    const { data: model } = await db.from("provider_models").select("provider_id").eq("id", job.fallback_model_ref).maybeSingle();
    if (!model) throw new AppError(409, "model_unavailable", { ms: "Penyedia gantian tidak lagi aktif.", en: "The replacement provider is no longer active." });
    await change(["awaiting_approval"], {
      status: "queued", model_ref: job.fallback_model_ref, provider_id: model.provider_id, fallback_model_ref: null, submitted_at: null, external_ref: null,
      generation_id: null, lease_until: null, next_poll_at: null, error_code: null, error_message: null,
    });
    after(() => processJob(job.id));
  }
});
