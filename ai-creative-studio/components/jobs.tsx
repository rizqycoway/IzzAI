"use client";
import { ArrowRightLeft, Ban, Download, RotateCcw } from "lucide-react";
import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import useSWR, { useSWRConfig } from "swr";
import { api, type AssetView, type JobView } from "@/lib/client";
import { usePick, useT } from "./i18n";
import { Badge, Button, useAction } from "./ui";

export const isRunning = (j: JobView) => j.status === "queued" || j.status === "processing";
const isOpen = (j: JobView) => isRunning(j) || j.status === "awaiting_approval";

/** Follows jobs until they settle, and refreshes what they change. Asking also nudges the server to continue. */
export function useJobs(query: string | null, onSettled?: (job: JobView) => void) {
  const { mutate } = useSWRConfig();
  const seen = useRef(new Set<string>());
  const settled = useRef(onSettled);
  settled.current = onSettled;
  const swr = useSWR<JobView[]>(query === null ? null : `/api/jobs?${query}`, api, {
    refreshInterval: (jobs) => (jobs?.some(isRunning) ? 2500 : 0), keepPreviousData: true,
  });
  useEffect(() => {
    for (const j of swr.data ?? []) {
      if (isOpen(j)) seen.current.add(j.id);
      else if (seen.current.delete(j.id)) {
        settled.current?.(j);
        mutate((key) => typeof key === "string" && /^\/api\/(media|dashboard|projects|characters)/.test(key));
      }
    }
  }, [swr.data, mutate]);
  return swr;
}

export const newKey = () => crypto.randomUUID();
export type GenerateBody = Partial<{
  prompt: string; negativePrompt: string; modelRef: string | null; ratio: string | null; quality: string; count: number; referenceIds: string[]; characterIds: string[];
  projectId: string | null; sceneId: string | null; sourceId: string | null; characterId: string | null;
}>;
/** One key per press, so a repeated or retried request can't create two jobs. */
export const generate = (body: GenerateBody) => api<{ jobId: string; duplicate: boolean }>("/api/generate", "POST", { ...body, idempotencyKey: newKey() });

function Elapsed({ since }: { since: string }) {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => { const id = setInterval(() => setNow(Date.now()), 1000); return () => clearInterval(id); }, []);
  const s = Math.max(0, Math.round((now - new Date(since).getTime()) / 1000));
  return <span className="tabular-nums">{Math.floor(s / 60)}:{String(s % 60).padStart(2, "0")}</span>;
}

export function StatusBadge({ job }: { job: JobView }) {
  const t = useT();
  const map = {
    queued: ["plain", t("Menunggu giliran", "Queued")], processing: ["warn", t("Sedang menjana", "Generating")], awaiting_approval: ["warn", t("Perlu keputusan anda", "Needs your decision")],
    succeeded: ["good", t("Siap", "Done")], failed: ["bad", t("Gagal", "Failed")], cancelled: ["plain", t("Dibatalkan", "Cancelled")],
  } as const;
  const [tone, label] = map[job.status];
  return <Badge tone={tone}>{label}</Badge>;
}

export const ratioStyle = (ratio: string | null) => ({ aspectRatio: (ratio ?? "1:1").replace(":", " / ") });
export const download = (id: string) => { window.location.assign(`/api/media/${id}/download`); };

export function JobCard({ job, refresh, onOpen, actions, onRetry }: {
  job: JobView; refresh: () => void; onOpen?: (a: AssetView) => void; actions?: (a: AssetView) => ReactNode; onRetry?: () => void;
}) {
  const t = useT(); const pick = usePick(); const { run, busy } = useAction();
  const act = (action: string) => run(action, async () => { await api(`/api/jobs/${job.id}`, "POST", { action }); refresh(); });
  const slots = useMemo(() => Array.from({ length: job.count }), [job.count]);
  const tall = job.ratio === "9:16" || job.ratio === "4:5";
  return (
    <article className="rounded-2xl bg-panel p-4 sm:p-5">
      <header className="mb-3 flex flex-wrap items-center gap-x-3 gap-y-1.5 text-sm">
        <StatusBadge job={job} />
        <span className="font-medium">{job.provider}{job.model && <span className="font-normal text-mute"> {job.model}</span>}</span>
        {job.autoSelected && <span className="text-mute">{t("dipilih automatik", "chosen automatically")}</span>}
        <span className="ml-auto flex items-center gap-2 text-mute">
          {isRunning(job) ? <><Elapsed since={job.createdAt} /><Button look="ghost" icon={<Ban size={16} />} busy={busy === "cancel"} onClick={() => act("cancel")}>{t("Batalkan", "Cancel")}</Button></>
            : job.status === "succeeded" && <span>{job.cost ? `${t("Kos", "Cost")} ${job.cost.amount} ${job.cost.unit}` : t("Kos tidak diketahui", "Cost unknown")}</span>}
        </span>
      </header>
      {(isRunning(job) || job.status === "succeeded") && (
        <div className={`grid gap-3 ${job.count === 1 ? (tall ? "max-w-sm" : "max-w-3xl") : tall ? "grid-cols-2 xl:grid-cols-4" : "sm:grid-cols-2"}`} aria-busy={isRunning(job)}>
          {isRunning(job) && slots.map((_, i) => <div key={i} className="frame develop" style={ratioStyle(job.ratio)} />)}
          {job.images.map((a) => (
            <figure key={a.id}>
              <button className="frame block w-full overflow-hidden" onClick={() => onOpen?.(a)} aria-label={t(`Buka ${a.title}`, `Open ${a.title}`)}>
                <img src={job.count === 1 ? a.url : a.thumbUrl} alt={a.title} width={a.width} height={a.height} className="h-auto w-full" />
              </button>
              <figcaption className="mt-2 flex flex-wrap gap-1.5"><Button icon={<Download size={16} />} onClick={() => download(a.id)}>{t("Muat turun", "Download")}</Button>{actions?.(a)}</figcaption>
            </figure>
          ))}
        </div>
      )}
      {job.warnings.length > 0 && <p className="mt-3 text-[13px] text-warn">{job.warnings.join(". ")}</p>}
      {job.error && (
        <div className="rounded-xl bg-bad/10 px-4 py-3 text-sm">
          <p className="text-bad">{pick(job.error.text)}</p>
          {job.error.detail && <details className="mt-1.5 text-[13px] text-mute"><summary>{t("Butiran daripada penyedia", "Details from the provider")}</summary><p className="mt-1 break-words">{job.error.detail}</p></details>}
          {job.fallback ? (
            <div className="mt-3"><p>{t(`Teruskan dengan ${job.fallback.provider} (${job.fallback.model})? Penyedia ini mungkin mengenakan caj yang berbeza.`, `Continue with ${job.fallback.provider} (${job.fallback.model})? This provider may charge a different price.`)}</p>
              <div className="mt-3 flex flex-wrap gap-2"><Button look="primary" icon={<ArrowRightLeft size={16} />} busy={busy === "approve_fallback"} onClick={() => act("approve_fallback")}>{t(`Guna ${job.fallback.provider}`, `Use ${job.fallback.provider}`)}</Button>
                <Button look="ghost" onClick={() => act("decline_fallback")}>{t("Berhenti di sini", "Stop here")}</Button></div></div>
          ) : onRetry && <Button className="mt-3" icon={<RotateCcw size={16} />} onClick={onRetry}>{t("Jana semula", "Generate again")}</Button>}
        </div>
      )}
      <p className="mt-3 line-clamp-2 text-[13px] text-mute" title={job.prompt}>{job.prompt}</p>
    </article>
  );
}
