"use client";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { useT } from "@/components/i18n";
import { ProjectForm } from "@/components/project-form";
import { Button, LinkButton, PageHeader, useAction } from "@/components/ui";
import { api } from "@/lib/client";

export default function NewProject() {
  const t = useT(); const router = useRouter(); const { run, busy } = useAction();
  const [form, setForm] = useState({ title: "", description: "", category: "cinematic", style: "cinematic", ratio: "9:16" });
  const [error, setError] = useState<string | null>(null);
  return (
    <form className="max-w-2xl" onSubmit={(e) => {
      e.preventDefault();
      if (!form.title.trim()) return setError(t("Beri projek ini satu tajuk.", "Give this project a title."));
      run("create", async () => { const p = await api("/api/projects", "POST", form); router.push(`/scenes?project=${p.id}`); });
    }}>
      <PageHeader title={t("Projek baharu", "New project")} intro={t("Satu projek menyimpan babak, watak dan gambar bagi satu cerita.", "A project holds the scenes, characters and images of one story.")} />
      <ProjectForm value={form} error={error} onChange={(v) => { setForm(v); if (v.title.trim()) setError(null); }} />
      <div className="mt-7 flex flex-wrap gap-2"><Button type="submit" look="primary" busy={!!busy}>{t("Cipta projek", "Create project")}</Button><LinkButton look="ghost" href="/prompt-builder">{t("Biar AI tulis cerita", "Let AI write the story")}</LinkButton></div>
    </form>
  );
}
