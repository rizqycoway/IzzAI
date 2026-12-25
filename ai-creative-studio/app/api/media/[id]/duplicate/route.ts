import { route } from "@/lib/http/route";
import { ingestImage, ownAsset, readFile, viewAssets } from "@/lib/media";

export const POST = route({ access: "user", limit: [60, 3600, "duplicate"] }, async ({ params, user }) => {
  const a = await ownAsset(params.id);
  const copy = await ingestImage(await readFile(a.storage_path), {
    user_id: user.id, source: a.source, title: a.title, prompt: a.prompt, project_id: a.project_id, character_id: a.character_id, provider_name: a.provider_name, model_id: a.model_id,
  });
  return (await viewAssets([copy]))[0];
});
