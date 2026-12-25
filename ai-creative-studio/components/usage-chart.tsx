"use client";
import { useState } from "react";
import { useLocale, useT } from "./i18n";
export type Day = { day: string; succeeded: number; failed: number };
const OK = "#b99a3a", BAD = "#b84a5c";
export function UsageChart({ days }: { days: Day[] }) {
  const t = useT(); const locale = useLocale(); const [on, setOn] = useState<number | null>(null);
  const top = Math.max(...days.map((d) => Number(d.succeeded) + Number(d.failed)), 1); const step = Math.max(1, Math.ceil(top / 4)); const max = Math.ceil(top / step) * step;
  const date = (d: string) => new Date(`${d}T00:00:00Z`).toLocaleDateString(locale === "ms" ? "ms-MY" : "en-GB", { day: "numeric", month: "short", timeZone: "UTC" });
  const every = Math.ceil(days.length / 7); const d = on === null ? null : days[on];
  if (!days.some((x) => Number(x.succeeded) + Number(x.failed))) return <p className="text-mute">{t("Tiada permintaan dalam tempoh ini.", "No requests in this period.")}</p>;
  return (
    <div><ul className="mb-4 flex gap-5 text-sm">{[[OK, t("Berjaya", "Succeeded")], [BAD, t("Gagal", "Failed")]].map(([c, l]) => <li key={l} className="flex items-center gap-2"><span className="size-3 rounded-[3px]" style={{ background: c }} />{l}</li>)}</ul>
      <div className="relative ml-8 h-52" onPointerLeave={() => setOn(null)}>
        {Array.from({ length: max / step + 1 }, (_, i) => <div key={i} className="absolute inset-x-0 border-t border-line/50" style={{ bottom: `${(i * step / max) * 100}%` }}><span className="absolute -left-8 -top-2.5 w-6 text-right text-[13px] tabular-nums text-mute">{i * step}</span></div>)}
        <div className="absolute inset-0 flex">{days.map((x, i) => { const ok = Number(x.succeeded), bad = Number(x.failed); return <button key={x.day} type="button" aria-label={`${date(x.day)}: ${ok} ${t("berjaya", "succeeded")}, ${bad} ${t("gagal", "failed")}`} className="flex h-full flex-1 flex-col items-center justify-end gap-0.5 hover:bg-cream/5" onPointerEnter={() => setOn(i)} onFocus={() => setOn(i)} onBlur={() => setOn(null)}>
          {bad > 0 && <span className="w-3/5 max-w-6 rounded-t" style={{ height: `${(bad / max) * 100}%`, background: BAD }} />}{ok > 0 && <span className={`w-3/5 max-w-6 ${bad ? "" : "rounded-t"}`} style={{ height: `${(ok / max) * 100}%`, background: OK }} />}</button>; })}</div>
        {d && on !== null && <div className="pointer-events-none absolute top-0 z-10 whitespace-nowrap rounded-lg bg-raised px-3 py-2 text-[13px] shadow-lg" style={on < days.length / 2 ? { left: `${((on + 1) / days.length) * 100}%` } : { right: `${((days.length - on) / days.length) * 100}%` }}><p className="font-medium">{date(d.day)}</p><p>{d.succeeded} {t("berjaya", "succeeded")}</p><p>{d.failed} {t("gagal", "failed")}</p></div>}
      </div>
      <div className="ml-8 mt-2 flex text-[13px] text-mute">{days.map((x, i) => <span key={x.day} className="w-0 flex-1 whitespace-nowrap text-center">{i % every === 0 && <span className="inline-block -translate-x-1/2">{date(x.day)}</span>}</span>)}</div>
      <details className="mt-4 text-sm"><summary className="text-mute">{t("Lihat sebagai jadual", "View as table")}</summary><table className="mt-2 tabular-nums"><thead><tr className="text-left text-mute"><th className="pr-6 font-medium">{t("Tarikh", "Date")}</th><th className="pr-6 font-medium">{t("Berjaya", "Succeeded")}</th><th className="font-medium">{t("Gagal", "Failed")}</th></tr></thead><tbody>{days.map((x) => <tr key={x.day}><td className="pr-6">{date(x.day)}</td><td>{x.succeeded}</td><td>{x.failed}</td></tr>)}</tbody></table></details></div>
  );
}
