"use client";
import { Clapperboard, FolderPlus, Gauge, History, ImagePlus, Images, KeyRound, LogOut, Menu, PencilRuler, Settings, ShieldCheck, Sparkles, UserRound, X } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";
import { api, type Profile } from "@/lib/client";
import { useT } from "./i18n";
import { IconButton } from "./ui";

export function Mark() {
  return <svg viewBox="0 0 32 32" className="size-8 shrink-0" aria-hidden><g fill="none" stroke="var(--color-beige)" strokeWidth="2"><path d="M4 10V4h6M22 4h6v6M28 22v6h-6M10 28H4v-6" /></g><circle cx="16" cy="16" r="5" fill="var(--color-cream)" /></svg>;
}

export function Shell({ profile, children }: { profile: Profile; children: ReactNode }) {
  const t = useT();
  const path = usePathname();
  const [open, setOpen] = useState(false);
  useEffect(() => setOpen(false), [path]);
  const groups = [
    [["/dashboard", t("Papan pemuka", "Dashboard"), Gauge], ["/projects/new", t("Projek baharu", "New project"), FolderPlus]],
    [["/prompt-builder", t("Pembina prompt", "Prompt builder"), Sparkles], ["/image-generator", t("Penjana gambar", "Image generator"), ImagePlus], ["/image-editor", t("Editor gambar", "Image editor"), PencilRuler],
      ["/characters", t("Studio watak", "Character studio"), UserRound], ["/scenes", t("Pembina babak", "Scene builder"), Clapperboard]],
    [["/gallery", t("Galeri saya", "My gallery"), Images], ["/projects", t("Sejarah projek", "Project history"), History]],
    [...(profile.role === "admin" ? [["/api-manager", t("Pengurus API", "API manager"), KeyRound], ["/admin", t("Pentadbiran", "Admin dashboard"), ShieldCheck]] as const : []), ["/settings", t("Tetapan", "Settings"), Settings]],
  ] as (readonly [string, string, typeof Gauge])[][];
  const all = groups.flat().map(([href]) => href);
  // The longest match wins, so /projects/new doesn't also light up /projects.
  const current = all.filter((h) => path === h || path.startsWith(`${h}/`)).sort((a, b) => b.length - a.length)[0];
  const logout = async () => { await api("/api/auth/logout", "POST", {}); window.location.assign("/login"); };
  const name = profile.display_name || profile.email;

  return (
    <div className="lg:pl-64">
      <a href="#main" className="sr-only z-50 rounded-lg bg-cream px-4 py-2 text-ink focus:not-sr-only focus:fixed focus:left-4 focus:top-4">{t("Terus ke kandungan", "Skip to content")}</a>
      {open && <div className="fixed inset-0 z-30 bg-black/60 lg:hidden" onClick={() => setOpen(false)} />}
      <nav aria-label={t("Navigasi utama", "Main navigation")} className={`fixed inset-y-0 left-0 z-40 flex w-64 flex-col overflow-y-auto bg-panel px-3 py-4 transition-transform lg:visible lg:translate-x-0 ${open ? "translate-x-0" : "invisible -translate-x-full"}`}>
        <div className="mb-5 flex items-center justify-between px-2"><Link href="/dashboard" className="flex items-center gap-3 rounded-lg"><Mark /><span className="font-title text-[17px] leading-tight">AI Creative<br />Studio</span></Link>
          <IconButton label={t("Tutup menu", "Close menu")} className="lg:hidden" onClick={() => setOpen(false)}><X size={20} /></IconButton></div>
        {groups.map((group, i) => (
          <ul key={i} className="mb-3 border-b border-line/60 pb-3 last:border-0">
            {group.map(([href, label, Icon]) => (
              <li key={href}><Link href={href} aria-current={current === href ? "page" : undefined} className={`flex min-h-11 items-center gap-3 rounded-lg px-3 text-sm transition-colors ${current === href ? "bg-raised font-semibold text-cream" : "text-mute hover:bg-card hover:text-cream"}`}><Icon size={18} strokeWidth={1.75} />{label}</Link></li>
            ))}
          </ul>
        ))}
      </nav>
      <header className="sticky top-0 z-20 flex h-14 items-center gap-2 border-b border-line/60 bg-ink px-3 sm:px-6">
        <IconButton label={t("Buka menu", "Open menu")} aria-expanded={open} className="lg:hidden" onClick={() => setOpen(true)}><Menu size={21} /></IconButton>
        <Link href="/dashboard" className="font-title lg:hidden">AI Creative Studio</Link>
        <div className="ml-auto flex items-center gap-1"><Link href="/settings" className="hidden max-w-56 truncate rounded-lg px-3 py-2 text-sm text-mute hover:text-cream sm:block">{name}</Link>
          <IconButton label={t("Log keluar", "Log out")} onClick={logout}><LogOut size={18} /></IconButton></div>
      </header>
      <main id="main" className="mx-auto max-w-[1400px] px-4 py-7 sm:px-6 sm:py-9">{children}</main>
    </div>
  );
}
