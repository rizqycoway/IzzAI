import Link from "next/link";
export default function NotFound() {
  return <main className="flex min-h-dvh items-center justify-center p-6"><div className="frame px-10 py-14 text-center"><h1 className="text-2xl">Halaman ini tidak wujud</h1><Link className="mt-4 inline-block underline underline-offset-4" href="/dashboard">Kembali ke papan pemuka</Link></div></main>;
}
