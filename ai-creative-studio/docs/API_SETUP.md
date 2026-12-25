# Menyediakan API

Semua kunci dimasukkan dalam **Pengurus API** (pentadbir sahaja), bukan dalam fail atau kod.

## Google Gemini

1. Dapatkan kunci di https://aistudio.google.com/apikey. Penjanaan gambar mungkin memerlukan pengebilan diaktifkan pada projek Google itu; semak [halaman harga](https://ai.google.dev/gemini-api/docs/pricing).
2. **Pengurus API > Tambah API > Google Gemini**, tampal kunci, **Simpan dan uji sambungan**.
3. Semak hasil ujian. Setiap model disemak berasingan. Jika satu model gagal, klik **Semak senarai penyedia** dan pilih model yang tersedia untuk kunci anda.

Satu kunci Gemini digunakan untuk menjana gambar, mengedit gambar dan menulis cerita.

"Bersambung" bermaksud Google menerima kunci itu. Ia tidak membuktikan kuota atau pengebilan mencukupi: itu hanya diketahui apabila gambar pertama dijana.

## Penyedia lain

| Penyedia | Ujian sambungan |
| --- | --- |
| OpenAI, Replicate, Recraft | Menyemak kunci tanpa menjana gambar |
| FLUX (Black Forest Labs) | Menyemak kunci melalui baki kredit |
| Ideogram | Menghantar permintaan kosong yang tidak menjana gambar, kerana tiada alamat semakan khas |

Nama model dan format permintaan ditulis daripada SDK dan dokumentasi awam penyedia, tetapi belum diuji dengan kunci sebenar. Jika model sudah ditukar nama, tambah ID baharu di halaman penyedia tanpa mengubah kod.

## Pilih automatik

Studio memilih daripada penyedia aktif yang mempunyai kunci dan menyokong permintaan itu (nisbah, bilangan, gambar rujukan). Turutan: sudah bersambung, pilihan pengguna, pilihan pentadbir, model lalai, kualiti, harga.

Jika penyedia gagal, studio bertanya sebelum menggunakan penyedia lain, kecuali pengguna menghidupkan pertukaran automatik dalam Tetapan. Penolakan kandungan tidak pernah dihantar ke penyedia lain.

## Menukar kunci

Halaman penyedia > **Ganti dengan kunci baharu**. Kunci baharu diuji dahulu; kunci lama kekal jika ujian gagal. Menukar hos URL asas memadam kunci yang disimpan.

## API tersuai

Untuk API JSON dengan kunci dalam header. Contoh:

```json
{
  "request": { "model": "{{model}}", "prompt": "{{prompt}}", "size": "{{width}}x{{height}}", "n": "{{count}}" },
  "response": { "image": "data.*.url", "encoding": "url" },
  "test": { "path": "/v1/models" }
}
```

| Medan | Maksud |
| --- | --- |
| `request` | Badan permintaan. Placeholder: `prompt`, `negative_prompt`, `model`, `count`, `ratio`, `quality`, `width`, `height`; untuk teks juga `system` |
| `editRequest`, `editEndpoint` | Digunakan apabila ada gambar rujukan. Tambahan: `image_url`, `image_urls`, `image_base64` |
| `response.image` | Laluan ke gambar. `*` bermaksud setiap item dalam senarai |
| `response.encoding` | `url` atau `base64` |
| `response.text` | Laluan ke teks, jika API menulis teks |
| `poll` | Untuk API yang siap kemudian: `idPath`, `url` (dengan `{{id}}`), `statusPath`, `success`, `failure` |
| `test.path` | Alamat GET yang memerlukan kunci. Jangan guna alamat yang mengenakan caj |

Format lain memerlukan adapter baharu: tulis satu `ProviderAdapter` (`lib/providers/types.ts`), daftarkan dalam `lib/providers/registry.ts`, dan tambah jenisnya dalam `ADAPTER_TYPES` serta semakan `adapter_type` dalam pangkalan data.
