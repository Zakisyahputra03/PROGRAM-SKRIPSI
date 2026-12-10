# Deploy SIPRIJA ke Vercel (gratis) + MySQL Aiven (gratis)

Vercel hanya menjalankan kode aplikasi. Database MySQL memakai **Aiven** (gratis).
Model `.pkl`, foto, dan pratinjau import disimpan di database (`tabel_file`), karena disk Vercel
tidak bisa ditulis secara permanen.

Konfigurasi Vercel sudah ada di repo: `vercel.json` (menjalankan `wsgi.py`).

---

## 1. Buat database MySQL di Aiven

1. Daftar di <https://console.aiven.io/signup>.
2. **Services** → **Create service** → **MySQL** → paket **Free** → pilih region → **Create service**.
   (Jangan pilih menu *Deploy application*; di Aiven kita hanya membuat database.)
3. Tunggu status **Running**, lalu catat di **Overview** → **Connection information**:
   Host, Port, User (`avnadmin`), Password, Database name (`defaultdb`).
4. Download **CA certificate** → simpan sebagai `ca.pem` di folder project
   (tidak ikut ter-upload ke GitHub).

## 2. Isi database Aiven dari laptop (sekali saja)

1. Buat file **`.env.aiven`** di folder project:

   ```
   SECRET_KEY=bebas-untuk-langkah-ini
   DB_HOST=mysql-xxxx-namaanda.aivencloud.com
   DB_PORT=12345
   DB_USER=avnadmin
   DB_PASSWORD=password-dari-aiven
   DB_NAME=defaultdb
   DB_SSL_CA=ca.pem
   ```

2. PowerShell di folder project:

   ```powershell
   .\venv\Scripts\Activate.ps1
   $env:ENV_FILE = ".env.aiven"
   python scripts/init_db.py --train
   Remove-Item Env:ENV_FILE
   ```

   Pastikan muncul `Model #1 dilatih. Akurasi: ...`.

## 3. Isi Environment Variables di Vercel

1. Buat SECRET_KEY acak di PowerShell:

   ```powershell
   python -c "import secrets; print(secrets.token_hex(32))"
   ```

2. Dashboard Vercel → project **program-skripsi** → **Settings** → **Environment Variables**.
   Tambahkan satu per satu (centang Production, Preview, dan Development):

   | Key | Value |
   |---|---|
   | `SECRET_KEY` | hasil perintah di atas (**wajib**, kalau kosong login akan terus terlempar keluar) |
   | `DB_HOST` | host Aiven |
   | `DB_PORT` | port Aiven |
   | `DB_USER` | `avnadmin` |
   | `DB_PASSWORD` | password Aiven |
   | `DB_NAME` | `defaultdb` |
   | `DB_SSL_CA` | buka `ca.pem` dengan Notepad, salin **seluruh isinya** (dari `-----BEGIN CERTIFICATE-----` sampai `-----END CERTIFICATE-----`) |

   Pengaturan lain (HTTPS, log, folder sementara) otomatis aktif saat berjalan di Vercel.

## 4. Deploy ulang

Environment variable baru dipakai setelah deploy ulang:
**Deployments** → deployment teratas → menu **⋯** → **Redeploy**.
(Atau cukup `git push`; Vercel otomatis deploy setiap ada push ke `main`.)

Buka `https://program-skripsi-zeta.vercel.app`, login `admin` / `admin123`, lalu ganti password.

---

## Kalau masih error

- Dashboard Vercel → project → **Logs** (atau deployment → **Runtime Logs**). Cari baris `Traceback` / `Error`.
- **"This page is unavailable" / FUNCTION_INVOCATION_FAILED**: aplikasi crash saat start; lihat Logs.
- **Halaman "Database tidak tersedia"**: cek variabel `DB_*`, pastikan service Aiven **Running**, lalu Redeploy.
- **Error SSL / certificate**: pastikan `DB_SSL_CA` berisi seluruh isi `ca.pem` termasuk baris BEGIN dan END.
- **Build gagal karena ukuran terlalu besar** (*exceeds the maximum size*): library pandas + scikit-learn + scipy
  cukup besar dan bisa melewati batas Vercel. Jika ini terjadi, pakai Render (`docs/DEPLOY_RENDER.md`)
  yang tidak punya batas ukuran ini. Database Aiven yang sama tetap bisa dipakai.

## Batasan Vercel gratis

- Setiap request dibatasi waktu. Training dan import data skripsi (ratusan baris) aman; file yang
  sangat besar bisa terputus.
- Request pertama setelah lama tidak dibuka lebih lambat beberapa detik (*cold start*).
- Aiven gratis bisa dimatikan jika lama tidak dipakai; nyalakan lagi dari console Aiven (**Power on**).

## Database lokal (laptop)

Untuk database lokal yang dibuat sebelum perubahan ini, jalankan sekali (data tidak terhapus):

```powershell
python scripts/migrate_db.py
```
