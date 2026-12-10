# Deploy SIPRIJA ke Vercel (gratis) + database Supabase (gratis)

- **Vercel** menjalankan aplikasi (kode diambil otomatis dari GitHub setiap `git push`).
- **Supabase** menyediakan database **PostgreSQL**.
- Di laptop aplikasi tetap memakai **MySQL (XAMPP)** seperti biasa. Aplikasi otomatis memakai
  PostgreSQL jika `DATABASE_URL` diisi. Struktur tabelnya sama; versi PostgreSQL ada di
  `database/schema_postgres.sql`.
- Model `.pkl`, foto, dan pratinjau import disimpan di database (`tabel_file`), karena disk Vercel tidak permanen.

---

## 1. Buat project di Supabase

1. Buka <https://supabase.com> → **Start your project** → login dengan akun **GitHub**.
2. **New project**:
   - **Name**: `siprija`
   - **Database Password**: klik **Generate a password**, lalu **salin dan simpan** password ini.
   - **Region**: **Southeast Asia (Singapore)**
   - Klik **Create new project**, lalu tunggu beberapa menit.
3. Di halaman project, klik tombol **Connect** (di bagian atas).
4. Pilih tab **Connection String**, lalu cari bagian **Transaction pooler** dan salin URI-nya. Bentuknya:

   ```
   postgresql://postgres.abcdefghij:[YOUR-PASSWORD]@aws-0-ap-southeast-1.pooler.supabase.com:6543/postgres
   ```

   Pakai **Transaction pooler** (port **6543**), bukan *Direct connection*, karena Vercel tidak bisa
   memakai koneksi langsung. Biarkan teks `[YOUR-PASSWORD]` (atau `[YOUR-DATABASE-PASSWORD]`) apa adanya: aplikasi menggantinya
   otomatis dengan `DB_PASSWORD`.

## 2. Isi database Supabase dari laptop (sekali saja)

1. Di folder project, buat file baru **`.env.supabase`** (tidak ikut ter-upload ke GitHub):

   ```
   SECRET_KEY=bebas-untuk-langkah-ini
   DATABASE_URL=postgresql://postgres.abcdefghij:[YOUR-PASSWORD]@aws-0-ap-southeast-1.pooler.supabase.com:6543/postgres
   DB_PASSWORD=password-database-dari-langkah-1
   ```

2. PowerShell di folder project:

   ```powershell
   .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   $env:ENV_FILE = ".env.supabase"
   python scripts/init_db.py --train
   Remove-Item Env:ENV_FILE
   ```

   Pastikan muncul `Model #1 dilatih. Akurasi: 0.8500`.
   `Remove-Item Env:ENV_FILE` penting: setelah itu `python app.py` kembali memakai MySQL lokal.

3. (Opsional) Di Supabase → **Table Editor**, sekarang terlihat 6 tabel (`tabel_user`, `tabel_ruas_jalan`, dst.).

## 3. Isi Environment Variables di Vercel

1. Buat SECRET_KEY acak:

   ```powershell
   python -c "import secrets; print(secrets.token_hex(32))"
   ```

2. Dashboard Vercel → project **program-skripsi** → **Settings** → **Environment Variables**.
   Jika sebelumnya sudah menambahkan `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_NAME`, atau `DB_SSL_CA`, **hapus** semuanya.
   Tambahkan:

   | Key | Value |
   |---|---|
   | `SECRET_KEY` | hasil perintah di atas (**wajib**; kalau kosong, login akan terus terlempar keluar) |
   | `DATABASE_URL` | URI Transaction pooler dari langkah 1 (dengan `[YOUR-PASSWORD]` / `[YOUR-DATABASE-PASSWORD]` apa adanya) |
   | `DB_PASSWORD` | password database Supabase |

## 4. Deploy ulang

**Deployments** → deployment teratas → menu **⋯** → **Redeploy**.

Buka `https://program-skripsi-zeta.vercel.app`, login dengan `admin` / `admin123`, lalu ganti password.

---

## Update aplikasi

Cukup `git push` dari laptop. Vercel otomatis deploy ulang.

> **Jangan** menjalankan `init_db.py` lagi ke Supabase setelah aplikasi dipakai: skrip itu menghapus
> semua tabel lalu mengisi ulang data awal.

## Kalau ada error

- Dashboard Vercel → project → **Logs**. Cari baris `Traceback` / `Error`.
- **"This page is unavailable" / FUNCTION_INVOCATION_FAILED**: aplikasi crash, lihat Logs.
- **Halaman "Database tidak tersedia"**: cek `DATABASE_URL` dan `DB_PASSWORD` di Vercel; pastikan memakai
  URI **Transaction pooler** (port 6543). Lalu Redeploy.
- **`password authentication failed`**: password salah. Reset di Supabase → **Project Settings** →
  **Database** → **Reset database password**, lalu perbarui `DB_PASSWORD` (di Vercel dan `.env.supabase`).
- **Build gagal karena ukuran terlalu besar**: pakai Render (`docs/DEPLOY_RENDER.md`) dengan database Supabase yang sama.

## Batasan paket gratis

- **Supabase**: project gratis di-*pause* jika **7 hari** tidak ada aktivitas. Buka dashboard Supabase lalu
  klik **Restore project**; data tetap aman. Buka aplikasinya sesekali, terutama menjelang sidang.
- **Vercel**: request pertama setelah lama tidak dibuka lebih lambat beberapa detik. Setiap request
  dibatasi waktu; training dan import data skripsi (ratusan baris) aman.

## Keamanan Supabase

Supabase menyediakan API publik untuk tabel di skema `public`. `schema_postgres.sql` sudah mengaktifkan
**Row Level Security** di semua tabel tanpa policy, sehingga data (termasuk password hash) **tidak** bisa
dibaca lewat API tersebut. Aplikasi tetap bisa mengakses semuanya karena terhubung langsung sebagai pemilik tabel.
Jika Supabase menampilkan peringatan "RLS enabled, no policies", itu memang disengaja.
