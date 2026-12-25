"use client";
import { CATEGORIES, STYLES } from "@/lib/prompt/options";
import { useT } from "./i18n";
import { OptionSelect, RatioPicker, TextArea, TextField } from "./ui";

export type ProjectFields = { title: string; description: string; category: string; style: string; ratio: string };
export function ProjectForm({ value, onChange, error }: { value: ProjectFields; onChange: (v: ProjectFields) => void; error?: string | null }) {
  const t = useT(); const set = (k: keyof ProjectFields) => (v: string) => onChange({ ...value, [k]: v });
  return (
    <div className="space-y-5">
      <TextField label={t("Tajuk", "Title")} value={value.title} onChange={set("title")} error={error} maxLength={160} />
      <TextArea label={t("Tentang cerita ini", "About this story")} value={value.description} onChange={set("description")} maxLength={4000} />
      <div className="grid gap-5 sm:grid-cols-2"><OptionSelect label={t("Kategori", "Category")} options={CATEGORIES} value={value.category} onChange={set("category")} /><OptionSelect label={t("Gaya visual", "Visual style")} options={STYLES} value={value.style} onChange={set("style")} hint={t("Digunakan pada setiap babak supaya cerita kelihatan seragam.", "Applied to every scene so the story looks consistent.")} /></div>
      <RatioPicker value={value.ratio} onChange={set("ratio")} />
    </div>
  );
}
