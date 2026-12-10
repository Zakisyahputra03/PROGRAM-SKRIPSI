# Deploy SIPRIJA ke Render (gratis) + MySQL Aiven (gratis)

Hasil akhir: aplikasi online di `https://siprija.onrender.com` (atau nama serupa), dan
**setiap `git push` ke GitHub otomatis ter-deploy ulang**.

Pembagiannya:

| Bagian | Layanan | Keterangan |
|---|---|---|
| Aplikasi Flask | **Render** (Free) | menjalankan kode dari GitHub |
| Database MySQL | **Aiven** (Free) | Render tidak menyediakan MySQL |
| Model `.pkl` & foto | disimpan di **database** (`tabel_file`) | disk Render dikosongkan setiap restart |

---

## 1. Buat database MySQL di Aiven

1. Daftar di <https://console.aiven.io/signup> (bisa login dengan akun GitHub/Google).
2. **Create service** → pilih **MySQL** → pilih paket **Free** → pilih region terdekat → **Create service**.
3. Tunggu sampai statusnya **Running** (beberapa menit).
4. Di halaman **Overview** service tersebut, catat bagian **Connection information**:

   | Isian | Contoh |
   |---|---|
   | Host | `mysql-xxxx-namaanda.aivencloud.com` |
   | Port | `12345` |
   | User | `avnadmin` |
   | Password | (klik ikon mata untuk melihat) |
   | Database name | `defaultdb` |

5. Di bagian yang sama, klik **CA certificate** → **Download**. Simpan file `ca.pem`
   ke folder project (`PROGRAM-SKRIPSI\ca.pem`). File ini tidak ikut ter-upload ke GitHub (sudah di `.gitignore`).

## 2. Isi database Aiven dari laptop

Langkah ini dijalankan **sekali saja**, dari laptop, karena Render gratis tidak menyediakan console.

1. Di folder project, buat file baru bernama **`.env.aiven`** berisi (ganti dengan data dari langkah 1):

   ```
   SECRET_KEY=bebas-untuk-langkah-ini
   DB_HOST=mysql-xxxx-namaanda.aivencloud.com
   DB_PORT=12345
   DB_USER=avnadmin
   DB_PASSWORD=password-dari-aiven
   DB_NAME=defaultdb
   DB_SSL_CA=ca.pem
   ```

2. Buka PowerShell di folder project, lalu:

   ```powershell
   .\venv\Scripts\Activate.ps1
   $env:ENV_FILE = ".env.aiven"
   python scripts/init_db.py --train
   Remove-Item Env:ENV_FILE
   ```

   Pastikan di akhir muncul `Model #1 dilatih. Akurasi: ...`.

   > `Remove-Item Env:ENV_FILE` penting: setelah itu `python app.py` kembali memakai database lokal (`.env`).

## 3. Deploy ke Render

1. Daftar di <https://dashboard.render.com/register> dengan **akun GitHub** Anda.
2. Klik **New +** → **Blueprint**.
3. Hubungkan akun GitHub bila diminta, lalu pilih repo **`PROGRAM-SKRIPSI`** → **Connect**.
   Render membaca file `render.yaml` di repo secara otomatis.
4. Render meminta nilai untuk variabel berikut. Isi dengan data Aiven dari langkah 1:

   | Variabel | Isi |
   |---|---|
   | `DB_HOST` | host Aiven |
   | `DB_PORT` | port Aiven |
   | `DB_USER` | `avnadmin` |
   | `DB_PASSWORD` | password Aiven |
   | `DB_NAME` | `defaultdb` |
   | `DB_SSL_CA` | buka `ca.pem` dengan Notepad, **salin seluruh isinya** (dari `-----BEGIN CERTIFICATE-----` sampai `-----END CERTIFICATE-----`), lalu tempel di sini |

   Variabel lain (`SECRET_KEY`, `PYTHON_VERSION`, dll.) sudah diisi otomatis oleh `render.yaml`.

5. Klik **Apply**. Proses build pertama memakan waktu sekitar 5–10 menit.
6. Setelah status **Live**, buka service **siprija** → link `https://siprija-xxxx.onrender.com` di bagian atas.

## 4. Coba aplikasinya

Login dengan `admin` / `admin123` lalu ganti password saat diminta. Lakukan juga untuk `petugas` / `petugas123`.

---

## Update aplikasi

Cukup push perubahan dari laptop:

```powershell
git add .
git commit -m "pesan perubahan"
git push
```

Render otomatis build dan deploy ulang dalam beberapa menit (lihat tab **Events** di dashboard Render).

> **Jangan** menjalankan `init_db.py` lagi ke database Aiven yang sudah dipakai: skrip itu menghapus (DROP)
> semua tabel lalu mengisi ulang data awal.

## Kalau ada error

- Dashboard Render → service **siprija** → tab **Logs**. Error terbaru ada di bawah.
- **Build gagal**: lihat pesan di Logs saat build, biasanya soal `pip install`.
- **Halaman "Database tidak tersedia"**: cek variabel `DB_*` di tab **Environment** (Render), pastikan service Aiven
  statusnya **Running**, lalu **Manual Deploy** → **Restart service**.
- **Error SSL / certificate**: pastikan `DB_SSL_CA` berisi seluruh isi `ca.pem`, termasuk baris BEGIN dan END.

## Batasan paket gratis

- **Render**: jika 15 menit tidak ada yang membuka, aplikasi "tidur". Saat dibuka lagi, tunggu sekitar
  **1 menit** sampai muncul. Buka aplikasinya beberapa menit sebelum sidang/demo.
- **Render**: RAM 512 MB. Cukup untuk data skripsi (ratusan sampai beberapa ribu baris).
- **Aiven**: layanan gratis bisa dimatikan jika lama tidak dipakai. Aiven mengirim email pemberitahuan;
  nyalakan lagi dari console Aiven (**Power on**). Data tetap tersimpan.

## Menjalankan di laptop setelah perubahan ini

Model `.pkl` dan foto sekarang disimpan di tabel `tabel_file`. Untuk database lokal yang dibuat sebelum
perubahan ini, tambahkan tabelnya sekali (data lama tidak terhapus):

```powershell
python scripts/migrate_db.py
```

Model dan foto lama yang masih berupa file di `ml/saved_models/` dan `uploads/foto/` tetap bisa dibaca.
