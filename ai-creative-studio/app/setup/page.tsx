import { redirect } from "next/navigation";
import { missingEnv } from "@/lib/env";

export const dynamic = "force-dynamic";
const WHERE: Record<string, string> = {
  SUPABASE_URL: "Supabase, Project Settings, Data API: Project URL.",
  SUPABASE_PUBLISHABLE_KEY: "Supabase, Project Settings, API Keys: publishable key.",
  SUPABASE_SECRET_KEY: "Supabase, Project Settings, API Keys: secret key. Simpan di pelayan sahaja.",
  CREDENTIALS_ENCRYPTION_KEY: "Jalankan: npm run generate-key",
  APP_URL: "Alamat laman ini, contohnya http://localhost:3000",
};
export default function Setup() {
  const missing = missingEnv();
  if (!missing.length) redirect("/login");
  return (
    <main className="mx-auto max-w-2xl px-5 py-16">
      <h1 className="text-3xl">Sediakan studio anda</h1>
      <p className="mt-3 text-mute">Studio belum boleh dibuka kerana tetapan pelayan ini belum diisi. Tambahkannya dalam <code>.env.local</code> atau dalam Vercel (Settings, Environment Variables), kemudian mulakan semula aplikasi.</p>
      <ul className="mt-6 divide-y divide-line rounded-2xl bg-panel px-5">
        {missing.map((name) => <li key={name} className="py-4"><code className="font-semibold text-beige">{name}</code><p className="mt-1 text-sm text-mute">{WHERE[name]}</p></li>)}
      </ul>
      <p className="mt-6 text-sm text-mute">Panduan penuh ada dalam README.md dan docs/DEPLOYMENT.md.</p>
    </main>
  );
}
