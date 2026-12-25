# Deploy ke Supabase dan Vercel

## 1. Supabase

1. Cipta projek di https://supabase.com/dashboard.
2. Jalankan migrasi:
   ```bash
   npx supabase login
   npx supabase link --project-ref RUJUKAN_PROJEK
   npx supabase db push
   ```
   Ini mencipta jadual, RLS dan bucket `media` yang peribadi.
3. **Authentication > URL Configuration**: Site URL = alamat aplikasi. Redirect URLs = `https://alamat-anda/auth/callback**`.
4. **Authentication > Emails**: sediakan SMTP sendiri. E-mel terbina dalam Supabase sangat terhad dan bukan untuk pengguna sebenar.
5. **Authentication > Rate Limits**: log masuk dibuat oleh pelayan, jadi Supabase melihat semua pengguna dari alamat IP yang sedikit. Naikkan had jika ramai pengguna. Aplikasi mempunyai had sendiri bagi setiap alamat IP dan e-mel.
6. Salin URL, publishable key dan secret key dari **Project Settings > API Keys**.

## 2. Vercel

1. Import repositori. Set **Root Directory** kepada `ai-creative-studio`.
2. Tambah pemboleh ubah persekitaran sebelum build pertama (`SUPABASE_URL` juga digunakan semasa build):

   | Nama | Nilai |
   | --- | --- |
   | `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, `SUPABASE_SECRET_KEY` | Dari langkah 1 |
   | `CREDENTIALS_ENCRYPTION_KEY` | `npm run generate-key`. Simpan salinan di tempat selamat: tanpanya semua kunci API perlu dimasukkan semula |
   | `APP_URL` | `https://alamat-anda`. Mesti sama tepat, jika tidak semua simpanan ditolak |
   | `CRON_SECRET` | Teks rawak panjang |

3. Deploy. Jika domain berubah, kemas kini `APP_URL` dan deploy semula.

## 3. Pentadbir pertama

Daftar melalui aplikasi, kemudian jalankan di komputer anda dengan `.env.local` yang menunjuk ke projek production:

```bash
npm run make-admin -- anda@contoh.com
```

Atau dalam SQL Editor: `update public.profiles set role = 'admin' where email = 'anda@contoh.com';`

Kemudian tambah kunci Gemini dalam Pengurus API. Tutup pendaftaran dalam **Pentadbiran > Tetapan sistem** jika studio ini untuk anda sahaja.

## Kerja latar

Kerja diproses selepas permintaan dijawab, dan disambung semula setiap kali pelayar bertanya status. `/api/cron` membersihkan kerja yang tertinggal dan muat naik yang tidak selesai. `vercel.json` menjadualkannya sekali sehari kerana pelan Hobby hanya membenarkan itu. Pada pelan Pro, tukar kepada `*/5 * * * *`.

Fungsi penjanaan boleh berjalan sehingga 300 saat. Pastikan had pelan Vercel anda membenarkannya.

## Menukar kunci penyulitan

1. Pindahkan nilai lama ke `CREDENTIALS_ENCRYPTION_KEY_PREVIOUS`, letak nilai baharu di `CREDENTIALS_ENCRYPTION_KEY`, deploy.
2. Masukkan semula kunci setiap penyedia dalam Pengurus API. Ia disulitkan dengan kunci baharu.
3. Buang `CREDENTIALS_ENCRYPTION_KEY_PREVIOUS`, deploy.

## Semakan selepas deploy

- Daftar, log masuk, log keluar dan set semula kata laluan (e-mel sampai dan pautannya membawa kembali ke aplikasi).
- Ujian sambungan Gemini lulus dan satu gambar berjaya dijana, disimpan dan dimuat turun.
- Akaun bukan pentadbir tidak nampak Pengurus API.
