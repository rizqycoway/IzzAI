"use client";
import { ExternalLink } from "lucide-react";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import useSWR from "swr";
import { usePick, useT } from "@/components/i18n";
import { blankModel, ConnectionForm, ModelFields, TestReport, type ConnectionFields, type ModelRow, type ProviderView, type TestResult } from "@/components/provider-form";
import { Button, Choices, ErrorNote, LinkButton, Loading, PageHeader, Panel, TextField } from "@/components/ui";
import { api, ApiError } from "@/lib/client";
import type { Preset } from "@/lib/providers/registry";

export default function Page() { return <Suspense fallback={<Loading />}><AddApi /></Suspense>; }
const CUSTOM = JSON.stringify({ request: { model: "{{model}}", prompt: "{{prompt}}" }, response: { image: "data.*.url", encoding: "url" }, test: { path: "/v1/models" } }, null, 2);

function AddApi() {
  const t = useT(); const pick = usePick(); const router = useRouter(); const asked = useSearchParams().get("type");
  const { data, error } = useSWR<{ presets: Preset[] }>("/api/admin/providers", api);
  const [type, setType] = useState(asked ?? "gemini"); const preset = data?.presets.find((p) => p.type === type);
  const [conn, setConn] = useState<ConnectionFields | null>(null); const [key, setKey] = useState(""); const [models, setModels] = useState<ModelRow[]>([]); const [main, setMain] = useState("");
  const [problem, setProblem] = useState<{ text: string; field?: string } | null>(null); const [busy, setBusy] = useState(false); const [done, setDone] = useState<{ provider: ProviderView; test: TestResult } | null>(null);
  useEffect(() => {
    if (!preset) return;
    setConn({ name: preset.type === "custom" ? "" : preset.label, base_url: preset.baseUrl, endpoint: "", auth_type: preset.authType, auth_header: preset.authHeader ?? "", config: preset.type === "custom" ? CUSTOM : "{}", categories: preset.categories });
    setModels(preset.models.length ? preset.models.map((m) => ({ ...blankModel(), model_id: m.modelId, label: m.label, tasks: m.tasks, ratios: m.ratios ?? [], qualities: m.qualities ?? [], max_references: m.maxReferences ?? 0, max_outputs: m.maxOutputs ?? 1, negative_prompt: !!m.negativePrompt, is_default: !!m.isDefault })) : [{ ...blankModel(), is_default: true }]);
    setMain(""); setProblem(null);
  }, [preset]);
  if (error) return <ErrorNote error={error} />;
  if (!data || !conn || !preset) return <Loading />;
  const custom = type === "custom"; const own = custom || !preset.models.length; const images = models.filter((m) => !m.tasks.includes("text")); const chosen = main || images.find((m) => m.is_default)?.model_id || images[0]?.model_id || "";

  if (done) return (
    <div className="max-w-2xl space-y-5"><PageHeader title={done.test.ok ? t(`${done.provider.name} bersambung`, `${done.provider.name} is connected`) : t("API disimpan, tetapi ujian gagal", "API saved, but the test failed")} />
      <TestReport test={done.test} /><div className="flex flex-wrap gap-2">{done.test.ok && <LinkButton look="primary" href="/image-generator">{t("Jana gambar pertama", "Generate the first image")}</LinkButton>}<LinkButton look={done.test.ok ? "soft" : "primary"} href={`/api-manager/${done.provider.id}`}>{done.test.ok ? t("Urus penyedia", "Manage provider") : t("Betulkan tetapan", "Fix the settings")}</LinkButton></div></div>);

  const submit = async () => {
    if (conn.auth_type !== "none" && !key.trim()) return setProblem({ field: "api_key", text: t("Tampal kunci API daripada penyedia.", "Paste the API key from the provider.") });
    let config; try { config = JSON.parse(conn.config || "{}"); } catch { return setProblem({ text: t("Betulkan format JSON dahulu.", "Fix the JSON format first.") }); }
    setBusy(true); setProblem(null);
    try {
      setDone(await api("/api/admin/providers", "POST", { ...conn, config, adapter_type: type, endpoint: conn.endpoint || null, auth_header: conn.auth_header || null, docs_url: preset.docsUrl || null, api_key: key.trim() || null,
        models: models.map((m) => (m.tasks.includes("text") ? m : { ...m, is_default: m.model_id === chosen })) }));
      setKey("");
    } catch (e) { setProblem(e instanceof ApiError ? { text: pick(e.text), field: e.field } : { text: t("Sesuatu tidak kena. Cuba lagi.", "Something went wrong. Try again.") }); } finally { setBusy(false); }
  };
  return (
    <form className="max-w-2xl" autoComplete="off" onSubmit={(e) => { e.preventDefault(); submit(); }}>
      <PageHeader title={t("Tambah API", "Add API")} />
      <div className="space-y-6">
        <Choices label={t("Penyedia", "Provider")} value={type} onChange={(v) => { setType(v); router.replace(`/api-manager/new?type=${v}`); }} options={data.presets.map((p) => ({ id: p.type, label: p.type === "custom" ? t("API tersuai", "Custom API") : p.label }))} />
        {conn.auth_type !== "none" && <div><TextField label={t("Kunci API", "API key")} type="password" autoComplete="new-password" spellCheck={false} value={key} onChange={(v) => { setKey(v); setProblem(null); }} error={problem?.field === "api_key" ? problem.text : null} hint={t("Disulitkan sebelum disimpan. Selepas ini hanya empat aksara terakhir dipaparkan.", "Encrypted before it's stored. After this only the last four characters are shown.")} />
          <p className="mt-2 flex flex-wrap gap-4 text-sm">{([[preset.keyUrl, t("Dapatkan kunci", "Get a key")], [preset.docsUrl, t("Dokumentasi", "Documentation")], [preset.pricingUrl, t("Harga rasmi", "Official pricing")]] as const).map(([href, label]) => href && <a key={label} href={href} target="_blank" rel="noreferrer" className="inline-flex min-h-8 items-center gap-1.5 text-beige underline underline-offset-4">{label}<ExternalLink size={14} /></a>)}</p></div>}
        {!own && <Choices label={t("Model gambar lalai", "Default image model")} value={chosen} onChange={setMain} options={images.map((m) => ({ id: m.model_id, label: m.label || m.model_id }))} />}
        {custom ? <Panel><h2 className="mb-4 text-lg">{t("Sambungan", "Connection")}</h2><ConnectionForm value={conn} onChange={setConn} custom /></Panel>
          : <details className="rounded-2xl bg-panel p-4 sm:p-5"><summary className="font-medium">{t("Tetapan lanjutan", "Advanced settings")}</summary><div className="mt-4"><ConnectionForm value={conn} onChange={setConn} custom={false} /></div></details>}
        {own && models[0] && <Panel><h2 className="mb-4 text-lg">Model</h2><ModelFields model={models[0]} onChange={(m) => setModels([m])} /></Panel>}
        {problem && problem.field !== "api_key" && <p role="alert" className="rounded-xl bg-bad/10 px-4 py-3 text-sm text-bad">{problem.text}</p>}
        <Button type="submit" look="primary" busy={busy}>{busy ? t("Menguji sambungan", "Testing the connection") : t("Simpan dan uji sambungan", "Save and test connection")}</Button>
      </div>
    </form>
  );
}
