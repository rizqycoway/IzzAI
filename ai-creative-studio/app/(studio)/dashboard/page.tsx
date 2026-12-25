"use client";
import { Clapperboard, ImagePlus, UserRound } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import useSWR from "swr";
import { AssetDialog } from "@/components/asset-dialog";
import { useT } from "@/components/i18n";
import { StatusBadge, useJobs } from "@/components/jobs";
import { Strip } from "@/components/media";
import { Badge, Empty, ErrorNote, LinkButton, Loading, PageHeader, Panel, RatioShape } from "@/components/ui";
import { api, type AssetView, type JobView, type Profile } from "@/lib/client";

type Data = { totals: { projects: number; images: number; characters: number }; projects: any[]; images: AssetView[]; jobs: JobView[]; providers: { id: string; name: string; status: string }[] };
export default function Dashboard() {
  const t = useT(); const [asset, setAsset] = useState<AssetView | null>(null);
  const { data, error, mutate } = useSWR<Data>("/api/dashboard", api);
  const { data: me } = useSWR<Profile>("/api/me", api);
  const { data: active } = useJobs("active=1");
  const create = [
    ["/image-generator", ImagePlus, t("Cipta gambar", "Create image"), t("Daripada prompt atau gambar rujukan", "From a prompt or a reference image")],
    ["/prompt-builder", Clapperboard, t("Cipta cerita", "Create story"), t("AI menulis babak, anda pilih gambarnya", "AI writes the scenes, you choose the pictures")],
    ["/characters", UserRound, t("Cipta watak", "Create character"), t("Wajah yang sama dalam setiap gambar", "The same face in every picture")],
  ] as const;
  return (
    <>
      <PageHeader title={t("Apa yang anda mahu cipta?", "What do you want to create?")} />
      <div className="grid gap-3 md:grid-cols-3">
        {create.map(([href, Icon, title, text]) => (
          <Link key={href} href={href} className="frame group flex items-start gap-4 bg-panel p-5 transition-colors hover:bg-card sm:p-6"><Icon size={26} strokeWidth={1.5} className="mt-1 shrink-0 text-beige" /><span><span className="block font-title text-xl">{title}</span><span className="mt-1 block text-sm text-mute">{text}</span></span></Link>
        ))}
      </div>
      {error ? <div className="mt-8"><ErrorNote error={error} retry={() => mutate()} /></div> : !data ? <div className="mt-8"><Loading /></div> : (
        <div className="mt-9 grid gap-8 xl:grid-cols-[1fr_340px]">
          <div className="min-w-0 space-y-9">
            <section>
              <div className="mb-3 flex items-baseline justify-between"><h2 className="text-xl">{t("Gambar terkini", "Recent images")}</h2><Link href="/gallery" className="text-sm text-mute underline underline-offset-4 hover:text-cream">{t("Buka galeri", "Open gallery")}</Link></div>
              {data.images.length ? <Strip items={data.images} onOpen={setAsset} /> : data.providers.length
                ? <Empty title={t("Belum ada gambar", "No images yet")} action={<LinkButton look="primary" href="/image-generator">{t("Jana gambar pertama", "Generate the first image")}</LinkButton>} />
                : <Empty title={t("Sambungkan penyedia AI dahulu", "Connect an AI provider first")} action={me?.role === "admin" && <LinkButton look="primary" href="/api-manager/new?type=gemini">{t("Tambah Google Gemini", "Add Google Gemini")}</LinkButton>}>{me?.role === "admin" ? t("Masukkan kunci API Gemini anda dan studio ini terus boleh menjana gambar.", "Enter your Gemini API key and the studio can generate images straight away.") : t("Pentadbir perlu menambah kunci API sebelum anda boleh menjana gambar.", "An administrator needs to add an API key before you can generate images.")}</Empty>}
            </section>
            <section>
              <h2 className="mb-3 text-xl">{t("Projek terkini", "Recent projects")}</h2>
              {data.projects.length ? <ul className="divide-y divide-line/60">{data.projects.map((p) => (
                <li key={p.id}><Link href={`/scenes?project=${p.id}`} className="flex min-h-14 items-center gap-4 rounded-lg px-2 py-3 hover:bg-panel"><span className="flex w-7 justify-center text-beige"><RatioShape ratio={p.ratio} size={24} /></span><span className="min-w-0 flex-1 truncate font-medium">{p.title}</span><span className="text-sm text-mute">{p.scenes[0]?.count ?? 0} {t("babak", "scenes")}</span></Link></li>
              ))}</ul> : <p className="text-mute">{t("Projek yang anda cipta akan muncul di sini.", "Projects you create will show up here.")} <Link className="underline underline-offset-4 hover:text-cream" href="/projects/new">{t("Mula projek baharu", "Start a new project")}</Link></p>}
            </section>
          </div>
          <aside className="space-y-4">
            <Panel><dl className="space-y-3">{([[t("Gambar dijana", "Images generated"), data.totals.images], [t("Projek", "Projects"), data.totals.projects], [t("Watak", "Characters"), data.totals.characters]] as const).map(([k, v]) => <div key={k} className="flex items-baseline justify-between"><dt className="text-mute">{k}</dt><dd className="font-title text-2xl">{v}</dd></div>)}</dl></Panel>
            <Panel><h2 className="mb-3 text-lg">{t("Kerja semasa", "Active jobs")}</h2>{active?.length ? <ul className="space-y-3">{active.map((j) => <li key={j.id} className="text-sm"><div className="flex items-center justify-between gap-2"><span className="truncate">{j.provider}</span><StatusBadge job={j} /></div><p className="mt-1 line-clamp-1 text-mute">{j.prompt}</p></li>)}</ul> : <p className="text-sm text-mute">{t("Tiada kerja sedang berjalan.", "Nothing is running.")}</p>}</Panel>
            <Panel><h2 className="mb-3 text-lg">{t("Penyedia AI", "AI providers")}</h2>{data.providers.length ? <ul className="space-y-2.5 text-sm">{data.providers.map((p) => <li key={p.id} className="flex items-center justify-between gap-2"><span>{p.name}</span><ProviderBadge status={p.status} /></li>)}</ul> : <p className="text-sm text-mute">{t("Belum ada yang bersambung.", "None connected yet.")}</p>}</Panel>
          </aside>
        </div>
      )}
      <AssetDialog asset={asset} onClose={() => setAsset(null)} />
    </>
  );
}
function ProviderBadge({ status }: { status: string }) {
  const t = useT();
  return status === "connected" ? <Badge tone="good">{t("Bersambung", "Connected")}</Badge> : status === "error" ? <Badge tone="bad">{t("Sambungan gagal", "Connection failed")}</Badge> : <Badge>{t("Belum diuji", "Not tested")}</Badge>;
}
