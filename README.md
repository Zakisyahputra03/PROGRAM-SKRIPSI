# SIPRIJA — Sistem Prediksi Prioritas Penanganan Jalan

Aplikasi web untuk **Dinas Pekerjaan Umum dan Penataan Ruang Kota Padang** yang memprediksi prioritas
penanganan infrastruktur jalan (**Tinggi / Sedang / Rendah**) berdasarkan tingkat kerusakan menggunakan
metode **Gaussian Naive Bayes**.

**Teknologi:** Python 3.12, Flask 3.1, scikit-learn (GaussianNB), Pandas, NumPy, joblib, MySQL 8.4 / MariaDB 10.4+
(lokal) / PostgreSQL – Supabase (hosting), SQLAlchemy Core + PyMySQL/psycopg2, semua query berparameter), Bootstrap 5, Chart.js, openpyxl, ReportLab.

---

## 1. Struktur Proyek

```
PROGRAM-SKRIPSI/
├── app.py                  # app factory, session timeout, error handler, filter template
├── config.py               # konfigurasi (dibaca dari .env)
├── requirements.txt
├── .env.example            # contoh konfigurasi -> salin menjadi .env
├── data/                   # dataset Excel (sumber seed)
├── database/
│   ├── schema.sql          # skema 6 tabel + index + foreign key
│   └── seed.sql            # 2 akun awal, 100 ruas, 100 data kerusakan berlabel
├── scripts/
│   ├── generate_seed.py    # membuat seed.sql dari file Excel
│   └── init_db.py          # menjalankan schema + seed (+ training model awal)
├── models/                 # akses database (repository)
│   ├── db.py               # engine SQLAlchemy, helper query berparameter
│   ├── user_repo.py  ruas_repo.py  kerusakan_repo.py
│   ├── model_repo.py  prediksi_repo.py  stats_repo.py
├── ml/                     # machine learning (tidak bergantung database)
│   ├── constants.py        # kategori valid, rentang numerik, fitur, rekomendasi
│   ├── preprocessing.py    # baca Excel/CSV (deteksi header), validasi, cleaning, one-hot
│   ├── trainer.py          # split stratified, GaussianNB, evaluasi
│   ├── predictor.py        # prediksi + penjelasan perhitungan (prior, likelihood, posterior)
│   └── saved_models/       # file model .pkl
├── routes/                 # blueprint Flask
│   ├── auth.py  dashboard.py  ruas.py  kerusakan.py  import_data.py
│   ├── training.py  prediksi.py  laporan.py  users.py
│   ├── utils.py            # dekorator akses, pagination, validasi form & file
│   └── export_utils.py     # ekspor Excel & PDF berkop dinas
├── templates/  static/     # tampilan (Bootstrap 5, Chart.js)
├── uploads/                # foto dokumentasi & file import sementara
├── logs/                   # app.log
├── tests/                  # pytest
└── docs/black_box_testing.md
```

## 2. Instalasi

### a. Prasyarat
- Python **3.12**
- MySQL **8.4** (atau MariaDB 10.4+ bawaan XAMPP)
- Koneksi internet saat membuka aplikasi (Bootstrap, ikon, dan Chart.js dimuat dari CDN)

### b. Virtualenv & dependensi (Windows PowerShell)
```powershell
cd "PROGRAM-SKRIPSI"
py -3.12 -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
(Linux/macOS: `python3.12 -m venv venv && source venv/bin/activate && pip install -r requirements.txt`)

### c. Konfigurasi
```powershell
Copy-Item .env.example .env
```
Isi `.env`: `SECRET_KEY` (string acak panjang), `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME=siprija`.
Membuat SECRET_KEY acak:
```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

### d. Setup database MySQL
Pastikan server MySQL berjalan (XAMPP: klik **Start** pada MySQL), lalu pilih salah satu cara:

**Cara 1 — skrip Python (disarankan, sekaligus melatih model awal):**
```powershell
python scripts/init_db.py --train
```

**Cara 2 — manual lewat klien MySQL / phpMyAdmin:**
```powershell
mysql -u root -p < database/schema.sql
mysql -u root -p < database/seed.sql
```
lalu login sebagai admin dan lakukan training di menu **Training Model**.

> ⚠️ `schema.sql` menghapus (DROP) tabel lama. Jangan jalankan ulang pada database yang sudah berisi data penting.

Jika dataset diganti, buat ulang seed: `python scripts/generate_seed.py path/ke/dataset.xlsx`.

### e. Menjalankan aplikasi
```powershell
python app.py
```
Buka <http://127.0.0.1:5000>. Alternatif: `flask --app app run`.

### f. Akun awal (wajib ganti password saat login pertama)
| Username | Password | Role |
|---|---|---|
| admin | admin123 | admin |
| petugas | petugas123 | user |

### g. Hosting (online)
Panduan langkah demi langkah (database PostgreSQL di Supabase, gratis):
- Vercel: [docs/DEPLOY_VERCEL.md](docs/DEPLOY_VERCEL.md)
- Render: [docs/DEPLOY_RENDER.md](docs/DEPLOY_RENDER.md)

Model `.pkl`, foto & pratinjau import disimpan di database (`tabel_file`);
untuk database lokal lama jalankan sekali `python scripts/migrate_db.py`.

## 3. Fitur

| Menu | Admin | User |
|---|---|---|
| Dashboard (kartu ringkasan, pie prioritas, bar per kecamatan, per tahun 2023–2026, 10 prediksi terbaru) | ✔ | ✔ |
| Data Ruas Jalan — CRUD, cari, filter, pagination (hapus: admin) | ✔ | ✔ (tanpa hapus) |
| Data Kerusakan — CRUD terhubung ke ruas, filter tahun/kecamatan/tingkat/prioritas, foto | ✔ | ✔ (tanpa hapus) |
| Import Data (.xlsx/.csv) — deteksi header otomatis / manual, pratinjau, laporan baris invalid, konfirmasi | ✔ | – |
| Training Model — 80:20 / 70:30 stratified, evaluasi, confusion matrix heatmap, riwayat & pilih model aktif | ✔ | – |
| Prediksi Prioritas (manual, per data kerusakan, massal) + penjelasan perhitungan Naive Bayes | ✔ | ✔ |
| Laporan Hasil Prediksi & Daftar Prioritas Ruas + ekspor Excel/PDF berkop dinas | ✔ | ✔ |
| Manajemen Pengguna | ✔ | – |

**Prioritas penanganan** pada dashboard dan daftar prioritas = label aktual (bila ada), selain itu hasil prediksi terakhir.

### Model Naive Bayes
- Fitur: `jenis_permukaan, fungsi_jalan, jenis_kerusakan, tingkat_kerusakan, riwayat_penanganan` (one-hot encoding)
  dan `persentase_kerusakan, panjang_kerusakan, volume_lalu_lintas` (numerik, distribusi Gaussian). Label: `prioritas`.
- `kode_ruas, nama_ruas, kecamatan, tanggal_survei` hanya identitas (tidak masuk model).
- Preprocessing: cek missing value → hapus baris tidak lengkap → hapus duplikat → one-hot.
- Split stratified dengan `random_state = 42` sehingga hasil dapat direproduksi.
- Model disimpan sebagai `.pkl` (joblib) berisi model + encoder + daftar kolom; metadata & metrik ke `tabel_model`.
- Hasil dengan dataset simulasi (100 data): **akurasi 85,00%** (80:20), **86,67%** (70:30).

## 4. Keamanan
- Password di-hash **bcrypt** (cost 12); kebijakan password minimal 8 karakter huruf+angka; wajib ganti password awal.
- Pembatasan login: 5 kali gagal → dikunci 5 menit (per username + IP).
- Session timeout **30 menit** tanpa aktivitas; cookie `HttpOnly`, `SameSite=Lax`.
- **SQL injection:** seluruh query memakai parameter bernama (`sqlalchemy.text` + `:param`); nama kolom/urutan dari whitelist.
- **XSS:** autoescape Jinja2; JavaScript mengisi DOM dengan `textContent`.
- **CSRF:** Flask-WTF `CSRFProtect` pada semua form dan request AJAX (header `X-CSRFToken`).
- Validasi input di klien (HTML5/Bootstrap) **dan** server.
- Upload: ekstensi + ukuran + signature isi file (foto JPG/PNG ≤ 2 MB, import XLSX/CSV ≤ 5 MB), nama file acak.
- Header keamanan (`X-Content-Type-Options`, `X-Frame-Options`), logging ke `logs/app.log`, halaman error yang jelas.

## 5. Pengujian
```powershell
python -m pytest -v
```
26 uji unit: preprocessing (deteksi header, normalisasi, validasi, cleaning, one-hot), training (split, metrik,
reproducibility), prediksi (probabilitas, waktu < 3 detik, kecocokan perhitungan manual dengan scikit-learn,
simpan/muat model), dan aplikasi (proteksi login & CSRF). Uji tidak memerlukan database.

Skenario **black box testing** untuk skripsi: [docs/black_box_testing.md](docs/black_box_testing.md).

## 6. Catatan
- Dataset bawaan adalah **data simulasi**. Untuk hasil penelitian, ganti dengan data survei asli Dinas PUPR
  lalu jalankan `generate_seed.py` + `init_db.py --train`, atau gunakan menu Import Data.
- Penandatangan pada laporan PDF (`Kepala Bidang Bina Marga`) dapat diubah di `routes/export_utils.py`.
