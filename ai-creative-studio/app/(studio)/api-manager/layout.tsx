import { redirect } from "next/navigation";
import type { ReactNode } from "react";
import { currentProfile } from "@/lib/auth";

export default async function AdminOnly({ children }: { children: ReactNode }) {
  if ((await currentProfile())?.role !== "admin") redirect("/dashboard");
  return children;
}
