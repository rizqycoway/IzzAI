import { after } from "next/server";
import { route } from "@/lib/http/route";
import { processJob } from "@/lib/jobs/process";
import { viewJobs } from "@/lib/jobs/view";

export const maxDuration = 300;

/** Asking about a job also moves it along: due provider polls run after the reply, and the lease stops double work. */
export const GET = route({ access: "user" }, async ({ req }) => {
  const q = req.nextUrl.searchParams;
  const uuids = (q.get("ids") ?? "").split(",").filter((id) => /^[0-9a-f-]{36}$/.test(id)).slice(0, 50);
  const project = q.get("project");
  const jobs = await viewJobs({ ids: q.has("ids") ? uuids : undefined, active: q.get("active") === "1", limit: 50, projectId: /^[0-9a-f-]{36}$/.test(project ?? "") ? project! : undefined });
  const running = jobs.filter((j) => j.status === "queued" || j.status === "processing");
  if (running.length) after(() => Promise.allSettled(running.map((j) => processJob(j.id))));
  return jobs;
});
