# AI Creative Studio

Studio web untuk menjana dan mengedit gambar, membina watak yang konsisten, dan menyusun papan cerita. Antara muka dalam Bahasa Melayu (utama) dan Inggeris. Gambar sahaja: tiada penjanaan video.

## Mula di komputer sendiri

Perlu Node.js 22 atau lebih baharu, dan Docker (untuk Supabase setempat) atau satu projek Supabase.

```bash
cd ai-creative-studio
npm install
npx supabase start                 # atau guna projek Supabase anda, lihat docs/DEPLOYMENT.md
npx supabase status -o env         # ambil API_URL, PUBLISHABLE_KEY, SECRET_KEY
cp .env.example .env.local         # isi nilainya
npm run generate-key               # untuk CREDENTIALS_ENCRYPTION_KEY
npm run dev
```

1. Buka http://localhost:3000 dan daftar akaun.
2. Jadikan akaun itu pentadbir: `npm run make-admin -- anda@contoh.com`
3. Muat semula, buka **Pengurus API**, pilih **Google Gemini**, tampal kunci, kemudian **Simpan dan uji sambungan**.
4. Buka **Penjana gambar**.

Jika tetapan persekitaran tidak lengkap, aplikasi menunjukkan halaman persediaan yang menamakan apa yang kurang.

Dokumen lain: [docs/API_SETUP.md](docs/API_SETUP.md) (penyedia dan API tersuai), [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) (Supabase dan Vercel).

## Susunan kod

| Tempat | Isi |
| --- | --- |
| `app/(studio)` | Halaman selepas log masuk |
| `app/api` | API pelayan. Setiap laluan melalui `lib/http/route.ts` (asal, peranan, had kadar, pengesahan input) |
| `lib/providers` | Satu adapter bagi setiap penyedia, pemilihan model dan ujian sambungan |
| `lib/jobs` | Kerja latar: cipta, proses, sambung semula, tukar penyedia |
| `lib/security` | Penyulitan kunci, sekatan alamat dalaman, penapisan log, had kadar |
| `supabase/migrations` | Jadual, RLS dan fungsi pangkalan data |

## Keselamatan

- Kunci API disulitkan (AES-256-GCM) pada pelayan. Pelayar hanya menerima empat aksara terakhir. Jadual kunci tidak boleh dibaca oleh mana-mana pengguna.
- RLS dan kunci asing gabungan memastikan pengguna hanya mencapai data sendiri. Fail berada dalam bucket peribadi dengan pautan sementara.
- Permintaan keluar ke alamat dalaman disekat, termasuk selepas DNS diselesaikan. Dengan `PROVIDER_USE_ENV_PROXY=true`, proksi yang menyelesaikan DNS, jadi proksi itu mesti menyekat alamat dalaman.
- Jika kunci bocor, batalkan kunci itu di laman penyedia dahulu, kemudian ganti dalam Pengurus API.

## Kos

Harga hanya dipaparkan jika penyedia melaporkannya, atau pentadbir memasukkannya bersama pautan rasmi. Selain itu aplikasi menulis "tidak diketahui".

## Ujian

```bash
npm run typecheck
npm test                 # ujian unit
npm run test:e2e         # perlu Supabase setempat, ALLOW_PRIVATE_PROVIDER_HOSTS=true dan npm run dev
```

`test:e2e` **memadam semua penyedia API** dalam Supabase setempat dan menggunakan penyedia tiruan dalam `tests/`. Ia enggan berjalan terhadap pangkalan data yang bukan setempat. Penyedia tiruan tidak boleh digunakan dalam production.
