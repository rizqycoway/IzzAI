"use client";
import type { ReactNode } from "react";
import type { ConnectionTest, Task } from "@/lib/providers/types";
import type { Bilingual } from "@/lib/errors";
import { usePick, useT } from "./i18n";
import { Badge, Choices, Switch, TextField } from "./ui";

export type TestResult = ConnectionTest & { message: Bilingual };
export type ModelRow = {
  id?: string; model_id: string; label: string; tasks: Task[]; ratios: string[]; qualities: string[]; max_references: number; max_outputs: number; negative_prompt: boolean;
  enabled: boolean; is_default: boolean; price_amount: number | null; price_currency: string; price_source_url: string | null;
};
export type ProviderView = {
  id: string; name: string; adapter_type: string; categories: string[]; base_url: string; endpoint: string | null; auth_type: string; auth_header: string | null; config: Record<string, unknown>; docs_url: string | null;
  enabled: boolean; status: "connected" | "untested" | "error"; last_tested_at: string | null; last_test_result: TestResult | null; models: ModelRow[];
  credential: { masked: string; version: number; rotatedAt: string } | null; isDefaultImage: boolean; isDefaultText: boolean;
  recentErrors: { model_id: string | null; error_code: string; error_message: string; created_at: string }[];
};
export const blankModel = (): ModelRow => ({ model_id: "", label: "", tasks: ["text_to_image"], ratios: [], qualities: [], max_references: 0, max_outputs: 1, negative_prompt: false, enabled: true, is_default: false, price_amount: null, price_currency: "USD", price_source_url: null });

export function ProviderStatus({ provider: p }: { provider: Pick<ProviderView, "enabled" | "status" | "credential" | "auth_type"> }) {
  const t = useT();
  if (!p.enabled) return <Badge>{t("Dimatikan", "Disabled")}</Badge>;
  if (p.auth_type !== "none" && !p.credential) return <Badge tone="warn">{t("Tiada kunci API", "No API key")}</Badge>;
  return p.status === "connected" ? <Badge tone="good">{t("Bersambung", "Connected")}</Badge> : p.status === "error" ? <Badge tone="bad">{t("Sambungan gagal", "Connection failed")}</Badge> : <Badge>{t("Belum diuji", "Not tested")}</Badge>;
}

/** What the test really checked. A skipped check says so instead of passing. */
export function TestReport({ test }: { test: TestResult }) {
  const t = useT(); const pick = usePick();
  const names = { auth: t("Kunci API", "API key"), endpoint: t("Alamat API", "API address"), model: "Model" }; const states = { passed: ["good", t("Lulus", "Passed")], failed: ["bad", t("Gagal", "Failed")], skipped: ["plain", t("Tidak dapat disemak", "Couldn't be checked")] } as const;
  return (
    <div role="status" className={`rounded-xl px-4 py-3 text-sm ${test.ok ? "bg-good/10" : "bg-bad/10"}`}><p className={`font-medium ${test.ok ? "text-good" : "text-bad"}`}>{pick(test.message)}</p>
      <ul className="mt-2 space-y-1.5">{test.checks.map((c, i) => <li key={i} className="flex flex-wrap items-center gap-2"><Badge tone={states[c.state][0]}>{states[c.state][1]}</Badge><span>{names[c.name]}</span>{c.detail && <span className="min-w-0 break-words text-mute">{c.detail}</span>}</li>)}</ul></div>
  );
}

function Checks<T extends string>({ label, all, value, onChange }: { label: string; all: [T, ReactNode][]; value: string[]; onChange: (v: T[]) => void }) {
  return <fieldset><legend className="mb-1.5 text-sm font-medium">{label}</legend><div className="flex flex-wrap gap-2">{all.map(([id, text]) => <label key={id} className="flex min-h-11 cursor-pointer items-center rounded-lg border border-line px-3 text-sm text-mute has-checked:border-beige has-checked:bg-raised has-checked:text-cream has-focus-visible:outline-2 has-focus-visible:outline-beige"><input type="checkbox" className="sr-only" checked={value.includes(id)} onChange={() => onChange((value.includes(id) ? value.filter((x) => x !== id) : [...value, id]) as T[])} />{text}</label>)}</div></fieldset>;
}

export function ModelFields({ model, onChange, idLocked }: { model: ModelRow; onChange: (m: ModelRow) => void; idLocked?: boolean }) {
  const t = useT(); const set = (patch: Partial<ModelRow>) => onChange({ ...model, ...patch }); const isText = model.tasks.includes("text");
  return (
    <div className="space-y-4">
      <div className="grid gap-4 sm:grid-cols-2"><TextField label={t("ID model", "Model ID")} value={model.model_id} readOnly={idLocked} onChange={(model_id) => set({ model_id })} hint={idLocked ? undefined : t("Tepat seperti dalam dokumentasi penyedia.", "Exactly as in the provider's documentation.")} /><TextField label={t("Nama paparan", "Display name")} value={model.label} onChange={(label) => set({ label })} maxLength={120} /></div>
      <Checks<Task> label={t("Boleh buat", "Can do")} value={model.tasks} onChange={(tasks) => set({ tasks })} all={[["text_to_image", t("Teks ke gambar", "Text to image")], ["image_to_image", t("Edit gambar", "Edit images")], ["text", t("Menulis teks", "Write text")]]} />
      {!isText && <><Checks label={t("Nisbah disokong", "Supported ratios")} value={model.ratios} onChange={(ratios) => set({ ratios })} all={["9:16", "16:9", "1:1", "4:5"].map((r) => [r, r])} />
        <div className="grid gap-4 sm:grid-cols-2"><TextField type="number" min={1} max={8} label={t("Gambar setiap permintaan", "Images per request")} value={String(model.max_outputs)} onChange={(v) => set({ max_outputs: Number(v) || 1 })} /><TextField type="number" min={0} max={20} label={t("Gambar rujukan maksimum", "Most reference images")} value={String(model.max_references)} onChange={(v) => set({ max_references: Number(v) || 0 })} /></div>
        <Switch label={t("Ada medan prompt negatif", "Has a negative prompt field")} checked={model.negative_prompt} onChange={(negative_prompt) => set({ negative_prompt })} /></>}
      <div className="grid gap-4 sm:grid-cols-[1fr_7rem_2fr]"><TextField type="number" min={0} step="any" label={t("Harga setiap gambar", "Price per image")} value={model.price_amount === null ? "" : String(model.price_amount)} onChange={(v) => set({ price_amount: v === "" ? null : Number(v) })} hint={t("Kosongkan jika tidak pasti.", "Leave empty if unsure.")} /><TextField label={t("Mata wang", "Currency")} value={model.price_currency} maxLength={3} onChange={(v) => set({ price_currency: v.toUpperCase() })} /><TextField type="url" label={t("Pautan harga rasmi", "Official price link")} value={model.price_source_url ?? ""} onChange={(v) => set({ price_source_url: v || null })} /></div>
      <Switch label={t("Model lalai penyedia ini", "Default model for this provider")} checked={model.is_default} onChange={(is_default) => set({ is_default })} />
    </div>
  );
}

export type ConnectionFields = { name: string; base_url: string; endpoint: string; auth_type: string; auth_header: string; config: string; categories: string[] };
export function ConnectionForm({ value, onChange, custom }: { value: ConnectionFields; onChange: (v: ConnectionFields) => void; custom: boolean }) {
  const t = useT(); const set = (patch: Partial<ConnectionFields>) => onChange({ ...value, ...patch });
  let bad = false; try { JSON.parse(value.config || "{}"); } catch { bad = true; }
  return (
    <div className="space-y-4">
      <TextField label={t("Nama penyedia", "Provider name")} value={value.name} onChange={(name) => set({ name })} maxLength={80} />
      <TextField label={t("URL asas", "Base URL")} type="url" value={value.base_url} onChange={(base_url) => set({ base_url })} hint={t("Kunci yang disimpan dipadam jika hos ini ditukar.", "A saved key is deleted if this host changes.")} />
      {custom && <><TextField label={t("Endpoint penjanaan", "Generation endpoint")} value={value.endpoint} onChange={(endpoint) => set({ endpoint })} placeholder="/v1/images" />
        <Choices label={t("Cara pengesahan", "Authentication")} value={value.auth_type} onChange={(auth_type) => set({ auth_type })} options={[{ id: "bearer", label: "Bearer token" }, { id: "header", label: t("Header tersendiri", "Custom header") }, { id: "none", label: t("Tiada", "None") }]} />
        {value.auth_type === "header" && <TextField label={t("Nama header", "Header name")} value={value.auth_header} onChange={(auth_header) => set({ auth_header })} placeholder="x-api-key" />}
        <Checks label={t("Kegunaan", "Used for")} value={value.categories} onChange={(categories) => set({ categories })} all={[["image_generation", t("Jana gambar", "Generate images")], ["image_editing", t("Edit gambar", "Edit images")], ["text_generation", t("Menulis teks", "Write text")]]} />
        <div><label className="mb-1.5 block text-sm font-medium" htmlFor="config">{t("Format permintaan dan jawapan (JSON)", "Request and response format (JSON)")}</label><textarea id="config" className="field font-mono text-[13px]" rows={16} spellCheck={false} aria-invalid={bad} value={value.config} onChange={(e) => set({ config: e.target.value })} /><p className={`mt-1.5 text-[13px] ${bad ? "text-bad" : "text-mute"}`}>{bad ? t("JSON ini belum sah. Semak koma dan tanda petik.", "This isn't valid JSON yet. Check commas and quotes.") : t("Jangan letak kunci API di sini. Lihat docs/API_SETUP.md untuk setiap medan.", "Don't put an API key here. See docs/API_SETUP.md for each field.")}</p></div></>}
    </div>
  );
}
