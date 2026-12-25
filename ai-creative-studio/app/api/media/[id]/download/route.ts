import { NextResponse } from "next/server";
import { route } from "@/lib/http/route";
import { ownAsset, signedDownload } from "@/lib/media";
export const GET = route({ access: "user" }, async ({ params }) => NextResponse.redirect(await signedDownload(await ownAsset(params.id))));
