import { after } from "next/server";
import { route } from "@/lib/http/route";
import { createImageJob, generateSchema } from "@/lib/jobs/create";
import { processJob } from "@/lib/jobs/process";

export const maxDuration = 300;

export const POST = route({ access: "user", body: generateSchema, limit: [40, 60, "generate"] }, async ({ user, body }) => {
  const job = await createImageJob(user, body);
  after(() => processJob(job.jobId));
  return job;
});
