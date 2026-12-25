import { route, must } from "@/lib/http/route";
import { viewJobs } from "@/lib/jobs/view";
import { viewAssets, type Asset } from "@/lib/media";
import { loadCandidates } from "@/lib/providers/router";
import { userClient } from "@/lib/supabase/server";

export const GET = route({ access: "user" }, async () => {
  const db = await userClient();
  const count = (table: string) => db.from(table).select("*", { count: "exact", head: true });
  const [projects, images, characters, recentProjects, recentImages, activeJobs, candidates] = await Promise.all([
    count("projects"), count("media_assets").neq("source", "uploaded"), count("characters"),
    db.from("projects").select("id, title, style, ratio, updated_at, scenes(count)").order("updated_at", { ascending: false }).limit(5),
    db.from("media_assets").select("*").neq("source", "uploaded").order("created_at", { ascending: false }).limit(8),
    viewJobs({ active: true, limit: 10 }), loadCandidates(),
  ]);
  const providers = new Map(candidates.filter((c) => c.hasCredential).map((c) => [c.providerId, { id: c.providerId, name: c.providerName, status: c.status }]));
  return {
    totals: { projects: projects.count ?? 0, images: images.count ?? 0, characters: characters.count ?? 0 },
    projects: must(recentProjects), images: await viewAssets(must(recentImages) as Asset[]), jobs: activeJobs, providers: [...providers.values()],
  };
});
