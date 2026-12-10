# Deploy SIPRIJA ke Render (gratis) + database Supabase (gratis)

Alternatif Vercel. Database Supabase-nya sama; konfigurasi Render sudah ada di `render.yaml`.

## 1. Siapkan database Supabase

Ikuti langkah **1** dan **2** di [DEPLOY_VERCEL.md](DEPLOY_VERCEL.md): buat project Supabase, salin URI
**Transaction pooler**, lalu isi database dari laptop dengan `init_db.py --train`.
Jika database Supabase sudah terisi (misalnya sudah dipakai untuk Vercel), lewati langkah ini.

## 2. Deploy ke Render

1. Daftar di <https://dashboard.render.com/register> dengan **akun GitHub**.
2. **New +** → **Blueprint** → pilih repo **`PROGRAM-SKRIPSI`** → **Connect**.
3. Isi variabel yang diminta:

   | Variabel | Isi |
   |---|---|
   | `DATABASE_URL` | URI Transaction pooler Supabase (dengan `[YOUR-PASSWORD]` / `[YOUR-DATABASE-PASSWORD]` apa adanya) |
   | `DB_PASSWORD` | password database Supabase |

   `SECRET_KEY` dan pengaturan lain sudah diisi otomatis oleh `render.yaml`.
4. Klik **Apply**. Build pertama memakan waktu sekitar 5–10 menit.
5. Setelah status **Live**, buka link `https://siprija-xxxx.onrender.com`, login `admin` / `admin123`, lalu ganti password.

Setiap `git push` ke GitHub otomatis ter-deploy ulang.

## Kalau ada error

Dashboard Render → service **siprija** → tab **Logs**. Lihat juga bagian "Kalau ada error" di
[DEPLOY_VERCEL.md](DEPLOY_VERCEL.md) untuk masalah koneksi database.

## Batasan paket gratis

- Render: aplikasi "tidur" jika 15 menit tidak dibuka; saat dibuka lagi tunggu sekitar 1 menit.
- Supabase: project di-*pause* jika 7 hari tidak ada aktivitas; klik **Restore project** di dashboard Supabase.
