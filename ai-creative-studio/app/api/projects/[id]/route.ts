import { route, must } from "@/lib/http/route";
import { loadProject } from "@/lib/projects";
import { projectSchema } from "@/lib/schemas";
import { userClient } from "@/lib/supabase/server";

export const GET = route({ access: "user" }, ({ params }) => loadProject(params.id));
// Fields left out must stay as they are, so the defaults used on create don't apply here.
const patch = projectSchema.extend({
  description: projectSchema.shape.description.unwrap(), category: projectSchema.shape.category.unwrap(),
  style: projectSchema.shape.style.unwrap(), ratio: projectSchema.shape.ratio.unwrap(),
}).partial();
export const PATCH = route({ access: "user", body: patch }, async ({ params, body }) =>
  must(await (await userClient()).from("projects").update(body).eq("id", params.id).select().single()));
export const DELETE = route({ access: "user" }, async ({ params }) => {
  must(await (await userClient()).from("projects").delete().eq("id", params.id).select("id").single());
});
