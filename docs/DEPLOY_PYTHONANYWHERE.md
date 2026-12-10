# Deploy SIPRIJA ke PythonAnywhere (gratis)

Hasil akhir: aplikasi bisa dibuka di `https://USERNAME.pythonanywhere.com`.
Ganti setiap `USERNAME` di panduan ini dengan username akun PythonAnywhere Anda.

PythonAnywhere dipilih karena paket gratisnya (Beginner) sudah termasuk **MySQL** dan
**penyimpanan file permanen** (foto dokumentasi dan file model `.pkl` tidak hilang saat restart).

---

## 1. Buat akun

Daftar di <https://www.pythonanywhere.com> → **Pricing & signup** → **Create a Beginner account** (gratis).

## 2. Buat database MySQL

1. Buka tab **Databases**.
2. Isi **MySQL password**, lalu klik **Initialize MySQL**. Catat password ini.
3. Di bagian **Create a database**, ketik `siprija` lalu **Create**.
   Nama database yang terbentuk: **`USERNAME$siprija`**.
4. Catat **Database host address**, bentuknya: `USERNAME.mysql.pythonanywhere-services.com`.

## 3. Ambil kode dari GitHub dan install library

Buka tab **Consoles** → **Bash**, lalu jalankan:

```bash
git clone https://github.com/Zakisyahputra03/PROGRAM-SKRIPSI.git
cd PROGRAM-SKRIPSI
python3.12 -m venv venv
source venv/bin/activate
pip install --no-cache-dir -r requirements.txt
```

> Jika repo GitHub Anda **private**, `git clone` akan meminta username dan password.
> Isi password dengan **Personal Access Token** GitHub (Settings → Developer settings → Personal access tokens),
> bukan password akun GitHub.
>
> `--no-cache-dir` penting: kuota disk akun gratis hanya 512 MB.

## 4. Buat file `.env`

Masih di console yang sama:

```bash
python -c "import secrets; print(secrets.token_hex(32))"   # salin hasilnya untuk SECRET_KEY
nano .env
```

Isi seperti berikut (sesuaikan `USERNAME` dan password MySQL dari langkah 2):

```
SECRET_KEY=hasil-perintah-di-atas
FLASK_DEBUG=0

DB_HOST=USERNAME.mysql.pythonanywhere-services.com
DB_PORT=3306
DB_USER=USERNAME
DB_PASSWORD=password-mysql-dari-langkah-2
DB_NAME=USERNAME$siprija

SESSION_TIMEOUT_MINUTES=30
SESSION_COOKIE_SECURE=1
```

Simpan: `Ctrl+O`, `Enter`, lalu keluar: `Ctrl+X`.

## 5. Isi database dan latih model awal

```bash
python scripts/init_db.py --train
```

Pesan "Lewati pembuatan database" itu normal, karena database sudah dibuat di langkah 2.
Pastikan di akhir muncul `Model #1 dilatih. Akurasi: ...`.

## 6. Buat Web App

1. Buka tab **Web** → **Add a new web app** → **Next**.
2. Pilih **Manual configuration** (bukan "Flask") → **Python 3.12** → **Next**.
3. Di halaman konfigurasi web app, atur:

   | Bagian | Isi |
   |---|---|
   | **Source code** | `/home/USERNAME/PROGRAM-SKRIPSI` |
   | **Working directory** | `/home/USERNAME/PROGRAM-SKRIPSI` |
   | **Virtualenv** | `/home/USERNAME/PROGRAM-SKRIPSI/venv` |

4. Klik link **WSGI configuration file**, **hapus seluruh isinya**, ganti dengan:

   ```python
   import sys
   path = "/home/USERNAME/PROGRAM-SKRIPSI"
   if path not in sys.path:
       sys.path.insert(0, path)

   from wsgi import application  # noqa
   ```

   Klik **Save**.

5. Di bagian **Static files**, tambahkan:

   | URL | Directory |
   |---|---|
   | `/static/` | `/home/USERNAME/PROGRAM-SKRIPSI/static` |

6. Di bagian **Security**, aktifkan **Force HTTPS**.
7. Klik tombol hijau **Reload** di atas.

## 7. Coba aplikasinya

Buka `https://USERNAME.pythonanywhere.com`, login dengan `admin` / `admin123`.
Aplikasi akan langsung meminta ganti password. Lakukan juga untuk akun `petugas` / `petugas123`.

---

## Update aplikasi setelah ada perubahan kode

Setelah perubahan di-push ke GitHub dari laptop:

```bash
cd ~/PROGRAM-SKRIPSI
git pull
source venv/bin/activate
pip install --no-cache-dir -r requirements.txt   # hanya jika requirements.txt berubah
```

Lalu klik **Reload** di tab **Web**.

> **Jangan** menjalankan `init_db.py` lagi di server yang sudah dipakai: skrip itu menghapus (DROP)
> semua tabel dan mengisi ulang data awal.

## Kalau ada error

- Tab **Web** → **Log files** → buka **Error log** (baris paling bawah = error terbaru).
- Log aplikasi sendiri ada di `~/PROGRAM-SKRIPSI/logs/app.log`.
- Halaman "Database tidak tersedia": cek lagi `DB_HOST`, `DB_USER`, `DB_PASSWORD`, `DB_NAME` di `.env`
  (ingat ada tanda `$` di nama database), lalu **Reload**.
- Tampilan berantakan (CSS tidak muncul): cek pengaturan **Static files** di langkah 6.5.

## Batasan akun gratis

- Web app harus diperpanjang **setiap 3 bulan**: klik **Run until 3 months from today** di tab **Web**
  (ada email pengingat).
- Disk 512 MB dan jatah CPU harian terbatas. Cukup untuk demo dan sidang skripsi.
- Alamat web selalu `USERNAME.pythonanywhere.com` (domain sendiri perlu akun berbayar).
