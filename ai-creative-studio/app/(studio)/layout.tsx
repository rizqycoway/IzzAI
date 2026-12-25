import { redirect } from "next/navigation";
import type { ReactNode } from "react";
import { Shell } from "@/components/shell";
import { currentProfile } from "@/lib/auth";
import { missingEnv } from "@/lib/env";

export const dynamic = "force-dynamic";
export default async function StudioLayout({ children }: { children: ReactNode }) {
  if (missingEnv().length) redirect("/setup");
  const profile = await currentProfile();
  if (!profile || profile.is_suspended) redirect("/login");
  return <Shell profile={profile}>{children}</Shell>;
}
