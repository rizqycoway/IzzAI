"use client";
import { Check, LoaderCircle, X } from "lucide-react";
import Link from "next/link";
import { createContext, useCallback, useContext, useEffect, useId, useRef, useState, type ButtonHTMLAttributes, type ComponentProps, type ReactNode } from "react";
import { ApiError } from "@/lib/client";
import type { Option } from "@/lib/prompt/options";
import { usePick, useT } from "./i18n";

const cx = (...parts: (string | false | null | undefined)[]) => parts.filter(Boolean).join(" ");

const LOOK = {
  primary: "bg-cream text-ink hover:bg-white font-semibold",
  soft: "bg-raised text-cream hover:bg-line",
  ghost: "text-mute hover:text-cream hover:bg-card",
  danger: "border border-bad/60 text-bad hover:bg-bad/10",
};
const BASE = "inline-flex min-h-11 items-center justify-center gap-2 rounded-lg px-4 text-sm transition-colors active:translate-y-px disabled:opacity-50 disabled:active:translate-y-0";

export function Button({ look = "soft", busy, icon, children, className, ...props }: ButtonHTMLAttributes<HTMLButtonElement> & { look?: keyof typeof LOOK; busy?: boolean; icon?: ReactNode }) {
  return (
    <button type="button" {...props} disabled={props.disabled || busy} aria-busy={busy} className={cx(BASE, LOOK[look], className)}>
      {busy ? <LoaderCircle size={17} className="animate-spin" /> : icon}{children}
    </button>
  );
}
export const LinkButton = ({ look = "soft", icon, children, className, ...props }: ComponentProps<typeof Link> & { look?: keyof typeof LOOK; icon?: ReactNode }) =>
  <Link {...props} className={cx(BASE, LOOK[look], className as string)}>{icon}{children}</Link>;

export function IconButton({ label, children, className, ...props }: ButtonHTMLAttributes<HTMLButtonElement> & { label: string }) {
  return <button type="button" aria-label={label} title={label} {...props} className={cx("inline-flex size-11 shrink-0 items-center justify-center rounded-lg text-mute transition-colors hover:bg-raised hover:text-cream disabled:opacity-40", className)}>{children}</button>;
}

export function Field({ label, hint, error, children }: { label: string; hint?: ReactNode; error?: string | null; children: (props: { id: string; "aria-describedby"?: string; "aria-invalid"?: boolean }) => ReactNode }) {
  const id = useId();
  const note = error || hint;
  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block text-sm font-medium">{label}</label>
      {children({ id, "aria-describedby": note ? `${id}-note` : undefined, "aria-invalid": error ? true : undefined })}
      {note && <p id={`${id}-note`} className={cx("mt-1.5 text-[13px] leading-snug", error ? "text-bad" : "text-mute")}>{note}</p>}
    </div>
  );
}
type TextProps = { label: string; value: string; onChange: (v: string) => void; hint?: ReactNode; error?: string | null };
export const TextField = ({ label, value, onChange, hint, error, ...rest }: TextProps & Omit<ComponentProps<"input">, "onChange" | "value">) =>
  <Field label={label} hint={hint} error={error}>{(p) => <input className="field" {...rest} {...p} value={value} onChange={(e) => onChange(e.target.value)} />}</Field>;
export const TextArea = ({ label, value, onChange, hint, error, ...rest }: TextProps & Omit<ComponentProps<"textarea">, "onChange" | "value">) =>
  <Field label={label} hint={hint} error={error}>{(p) => <textarea rows={3} {...rest} className={cx("field resize-y", rest.className)} {...p} value={value} onChange={(e) => onChange(e.target.value)} />}</Field>;
export const SelectField = ({ label, value, onChange, hint, children }: Omit<TextProps, "error"> & { children: ReactNode }) =>
  <Field label={label} hint={hint}>{(p) => <select className="field min-h-11" {...p} value={value} onChange={(e) => onChange(e.target.value)}>{children}</select>}</Field>;
export function OptionSelect({ options, blank, ...props }: { label: string; value: string; onChange: (v: string) => void; hint?: ReactNode; options: Option[]; blank?: string }) {
  const pick = usePick();
  return (
    <SelectField {...props}>
      {blank !== undefined && <option value="">{blank}</option>}
      {options.map((o) => <option key={o.id} value={o.id}>{pick(o.label)}</option>)}
    </SelectField>
  );
}

export function Switch({ label, hint, checked, onChange, disabled }: { label: string; hint?: string; checked: boolean; onChange: (v: boolean) => void; disabled?: boolean }) {
  return (
    <label className="flex min-h-11 cursor-pointer items-start justify-between gap-4 py-1.5">
      <span><span className="block text-sm font-medium">{label}</span>{hint && <span className="mt-0.5 block text-[13px] leading-snug text-mute">{hint}</span>}</span>
      <input type="checkbox" role="switch" className="peer sr-only" checked={checked} disabled={disabled} onChange={(e) => onChange(e.target.checked)} />
      <span aria-hidden className="relative mt-0.5 h-6 w-11 shrink-0 rounded-full bg-line transition-colors after:absolute after:left-0.5 after:top-0.5 after:size-5 after:rounded-full after:bg-cream after:transition-transform peer-checked:bg-beige peer-checked:after:translate-x-5 peer-checked:after:bg-ink peer-focus-visible:outline-2 peer-focus-visible:outline-offset-2 peer-focus-visible:outline-beige peer-disabled:opacity-50" />
    </label>
  );
}

/** One choice out of a few, as real radio buttons. */
export function Choices({ label, value, onChange, options, hint }: { label: string; value: string; onChange: (v: string) => void; hint?: string; options: { id: string; label: ReactNode; disabled?: boolean }[] }) {
  const name = useId();
  return (
    <fieldset>
      <legend className="mb-1.5 text-sm font-medium">{label}</legend>
      <div className="flex flex-wrap gap-2">
        {options.map((o) => (
          <label key={o.id} className={cx("flex min-h-11 cursor-pointer items-center gap-2 rounded-lg border px-3 text-sm transition-colors has-focus-visible:outline-2 has-focus-visible:outline-offset-2 has-focus-visible:outline-beige",
            value === o.id ? "border-beige bg-raised text-cream" : "border-line text-mute hover:text-cream", o.disabled && "pointer-events-none opacity-40")}>
            <input type="radio" className="sr-only" name={name} checked={value === o.id} disabled={o.disabled} onChange={() => onChange(o.id)} />{o.label}
          </label>
        ))}
      </div>
      {hint && <p className="mt-1.5 text-[13px] text-mute">{hint}</p>}
    </fieldset>
  );
}

/** Each ratio is drawn as the shape it produces. */
export function RatioShape({ ratio, size = 18 }: { ratio: string; size?: number }) {
  const [w, h] = ratio.split(":").map(Number);
  const scale = size / Math.max(w, h);
  return <span aria-hidden className="inline-block rounded-[2px] border-[1.5px] border-current" style={{ width: w * scale, height: h * scale }} />;
}
export function RatioPicker({ value, onChange, allowed, auto }: { value: string; onChange: (v: string) => void; allowed?: string[]; auto?: string }) {
  const t = useT();
  return <Choices label={t("Nisbah", "Aspect ratio")} value={value} onChange={onChange} options={[
    ...(auto ? [{ id: "", label: auto }] : []),
    ...["9:16", "16:9", "1:1", "4:5"].map((r) => ({ id: r, disabled: !!allowed?.length && !allowed.includes(r), label: <><RatioShape ratio={r} />{r}</> })),
  ]} />;
}

const TONES = { good: "bg-good/15 text-good", bad: "bg-bad/15 text-bad", warn: "bg-warn/15 text-warn", plain: "bg-raised text-mute" };
export const Badge = ({ tone = "plain", children }: { tone?: keyof typeof TONES; children: ReactNode }) =>
  <span className={cx("inline-flex items-center gap-1 whitespace-nowrap rounded-md px-2 py-0.5 text-[13px] font-medium", TONES[tone])}>{children}</span>;

export const PageHeader = ({ title, intro, children }: { title: string; intro?: ReactNode; children?: ReactNode }) => (
  <header className="mb-7 flex flex-wrap items-end justify-between gap-4">
    <div className="max-w-2xl"><h1 className="text-3xl sm:text-4xl">{title}</h1>{intro && <p className="mt-2 text-mute">{intro}</p>}</div>
    {children && <div className="flex flex-wrap gap-2">{children}</div>}
  </header>
);
export const Panel = ({ className, ...props }: ComponentProps<"section">) => <section {...props} className={cx("rounded-2xl bg-panel p-4 sm:p-5", className)} />;
export const Empty = ({ title, children, action }: { title: string; children?: ReactNode; action?: ReactNode }) => (
  <div className="frame flex flex-col items-center px-6 py-14 text-center"><h2 className="text-xl">{title}</h2>{children && <p className="mt-2 max-w-md text-mute">{children}</p>}{action && <div className="mt-5 flex flex-wrap justify-center gap-2">{action}</div>}</div>
);
export const Loading = ({ rows = 3 }: { rows?: number }) => <div role="status" aria-label="…" className="space-y-3">{Array.from({ length: rows }, (_, i) => <div key={i} className="develop h-20 rounded-xl" />)}</div>;

export function ErrorNote({ error, retry }: { error: unknown; retry?: () => void }) {
  const t = useT(); const pick = usePick();
  const message = error instanceof ApiError ? pick(error.text) : t("Sesuatu tidak kena. Cuba lagi.", "Something went wrong. Try again.");
  return <div role="alert" className="flex flex-wrap items-center justify-between gap-3 rounded-xl bg-bad/10 px-4 py-3 text-sm text-bad"><span>{message}</span>{retry && <Button look="ghost" onClick={retry}>{t("Cuba lagi", "Try again")}</Button>}</div>;
}

export function Dialog({ open, onClose, title, children, wide }: { open: boolean; onClose: () => void; title: string; children: ReactNode; wide?: boolean }) {
  const ref = useRef<HTMLDialogElement>(null);
  const t = useT();
  useEffect(() => {
    const el = ref.current;
    if (open && !el?.open) el?.showModal();
    if (!open && el?.open) el.close();
  }, [open]);
  // A native dialog traps focus, closes on Escape and returns focus by itself.
  return (
    <dialog ref={ref} onClose={onClose} onClick={(e) => e.target === ref.current && onClose()} aria-label={title}
      className={cx("m-auto max-h-[92dvh] w-[calc(100%-1.5rem)] overflow-y-auto rounded-2xl bg-panel text-cream", wide ? "max-w-5xl" : "max-w-lg")}>
      {open && <div className="p-5 sm:p-6"><div className="mb-4 flex items-start justify-between gap-4"><h2 className="pt-1.5 text-xl">{title}</h2><IconButton label={t("Tutup", "Close")} onClick={onClose}><X size={20} /></IconButton></div>{children}</div>}
    </dialog>
  );
}

type Ask = { title: string; body: string; action: string };
const FeedbackContext = createContext<{ toast: (text: string, tone?: "good" | "bad") => void; confirm: (ask: Ask) => Promise<boolean> }>({ toast: () => {}, confirm: async () => false });

export function FeedbackProvider({ children }: { children: ReactNode }) {
  const t = useT();
  const [toasts, setToasts] = useState<{ id: number; text: string; tone: "good" | "bad" }[]>([]);
  const [ask, setAsk] = useState<(Ask & { resolve: (v: boolean) => void }) | null>(null);
  const toast = useCallback((text: string, tone: "good" | "bad" = "good") => {
    const id = Date.now() + Math.random();
    setToasts((l) => [...l.slice(-2), { id, text, tone }]);
    setTimeout(() => setToasts((l) => l.filter((x) => x.id !== id)), tone === "bad" ? 8000 : 4000);
  }, []);
  const confirm = useCallback((a: Ask) => new Promise<boolean>((resolve) => setAsk({ ...a, resolve })), []);
  const answer = (v: boolean) => { ask?.resolve(v); setAsk(null); };
  return (
    <FeedbackContext.Provider value={{ toast, confirm }}>
      {children}
      <Dialog open={!!ask} onClose={() => answer(false)} title={ask?.title ?? ""}>
        <p className="text-mute">{ask?.body}</p>
        <div className="mt-6 flex justify-end gap-2"><Button look="ghost" onClick={() => answer(false)}>{t("Batal", "Cancel")}</Button><Button look="danger" onClick={() => answer(true)}>{ask?.action}</Button></div>
      </Dialog>
      <div aria-live="polite" className="pointer-events-none fixed inset-x-4 bottom-4 z-50 flex flex-col items-center gap-2 sm:items-end">
        {toasts.map((x) => <div key={x.id} className={cx("flex max-w-sm items-start gap-2 rounded-xl px-4 py-3 text-sm shadow-lg", x.tone === "bad" ? "bg-bad text-ink" : "bg-cream text-ink")}>{x.tone === "good" && <Check size={17} className="mt-0.5 shrink-0" />}{x.text}</div>)}
      </div>
    </FeedbackContext.Provider>
  );
}

/** Runs an action with a busy flag, and reports failure in the person's language. */
export function useAction() {
  const { toast, confirm } = useContext(FeedbackContext);
  const pick = usePick(); const t = useT();
  const [busy, setBusy] = useState<string | null>(null);
  const run = useCallback(async <T,>(name: string, work: () => Promise<T>, done?: string): Promise<T | undefined> => {
    setBusy(name);
    try {
      const result = await work();
      if (done) toast(done);
      return result;
    } catch (e) {
      toast(e instanceof ApiError ? pick(e.text) : t("Sesuatu tidak kena. Cuba lagi.", "Something went wrong. Try again."), "bad");
    } finally { setBusy(null); }
  }, [toast, pick, t]);
  return { busy, run, toast, confirm };
}
