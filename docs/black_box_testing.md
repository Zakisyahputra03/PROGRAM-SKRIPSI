# Skenario Pengujian Black Box — SIPRIJA

Kolom **Hasil Pengujian** diisi saat pengujian dilakukan (Sesuai / Tidak Sesuai). Hasil di bawah adalah hasil uji
pengembang pada 10 Desember 2026 (skrip uji otomatis terhadap aplikasi + MariaDB 10.4, dan pengecekan tampilan di
browser). Skenario timeout 30 menit diuji dengan memundurkan waktu aktivitas terakhir di sesi. Ulangi pengujian
secara manual di browser dan sesuaikan kolom hasil untuk laporan skripsi.

## Tabel 1. Pengujian Login

| No | Skenario Pengujian | Data Uji | Hasil yang Diharapkan | Hasil Pengujian |
|---|---|---|---|---|
| 1 | Login dengan username dan password benar | admin / (password valid) | Masuk ke halaman Dashboard | Sesuai |
| 2 | Login dengan password salah | admin / salah123 | Muncul pesan "Username atau password salah." | Sesuai |
| 3 | Login dengan field kosong | (kosong) / (kosong) | Muncul pesan "Username wajib diisi" dan "Password wajib diisi" | Sesuai |
| 4 | Login 5 kali gagal berturut-turut | admin / salah (5x) | Akun dikunci sementara 5 menit dengan pesan peringatan | Sesuai |
| 5 | Login pertama dengan akun awal | admin / admin123 | Diarahkan ke halaman Ganti Password, menu lain tidak bisa dibuka | Sesuai |
| 6 | Ganti password dengan password lemah | baru: 12345 | Muncul pesan minimal 8 karakter, huruf dan angka | Sesuai |
| 7 | Ganti password dengan konfirmasi berbeda | baru: Rahasia2026, ulang: Rahasia2025 | Muncul pesan "Konfirmasi password tidak sama." | Sesuai |
| 8 | Mengakses halaman tanpa login | buka /dashboard langsung | Diarahkan ke halaman login | Sesuai |
| 9 | Tidak ada aktivitas selama 30 menit | diam > 30 menit, lalu klik menu | Sesi berakhir, diarahkan ke login dengan pesan | Sesuai |
| 10 | User (non-admin) membuka menu Training | login sebagai petugas, buka /training | Muncul halaman "Akses ditolak" (403) | Sesuai |
| 11 | Logout | klik menu akun → Keluar | Sesi dihapus, kembali ke halaman login | Sesuai |

## Tabel 2. Pengujian Input Data Jalan (Ruas & Kerusakan)

| No | Skenario Pengujian | Data Uji | Hasil yang Diharapkan | Hasil Pengujian |
|---|---|---|---|---|
| 1 | Tambah ruas dengan data lengkap | RJ-PDG-101, Jl. Contoh, Aspal, Lokal, Pauh | Data tersimpan, muncul pesan berhasil | Sesuai |
| 2 | Tambah ruas dengan kode yang sudah ada | RJ-PDG-001 | Muncul pesan "Kode ruas sudah terdaftar." | Sesuai |
| 3 | Tambah ruas dengan field wajib kosong | nama ruas kosong | Form menandai field wajib, data tidak tersimpan | Sesuai |
| 4 | Input kode ruas berisi karakter berbahaya | `x' OR 1=1 --` | Ditolak dengan pesan format tidak valid | Sesuai |
| 5 | Input nama ruas berisi script | `<script>alert(1)</script>` | Disimpan sebagai teks biasa, script tidak dieksekusi | Sesuai |
| 6 | Ubah data ruas | ganti nama ruas | Data berubah, muncul pesan berhasil | Sesuai |
| 7 | Hapus ruas yang masih memiliki data kerusakan | ruas RJ-PDG-001 | Ditolak dengan pesan untuk menghapus data kerusakan dahulu | Sesuai |
| 8 | Cari dan filter ruas | cari "Sudirman", filter Padang Barat | Tabel hanya menampilkan data sesuai | Sesuai |
| 9 | Tambah data kerusakan lengkap tanpa prioritas | ruas, tanggal, Lubang, Berat, 55%, 250 m, 9000 | Tersimpan sebagai data belum berlabel | Sesuai |
| 10 | Persentase kerusakan di luar rentang | 150 | Muncul pesan "harus di antara 0 dan 100" | Sesuai |
| 11 | Tanggal survei di masa depan | tanggal besok | Muncul pesan tanggal tidak valid | Sesuai |
| 12 | Upload foto bukan gambar | file .png berisi teks | Muncul pesan "Isi file bukan gambar JPG/PNG yang valid." | Sesuai |
| 13 | Upload foto > 2 MB | foto 3 MB | Muncul pesan ukuran maksimal 2 MB | Sesuai |
| 14 | Filter data kerusakan | tahun 2024, tingkat Berat | Tabel menampilkan data sesuai filter, dengan pagination | Sesuai |

## Tabel 3. Pengujian Import Data

| No | Skenario Pengujian | Data Uji | Hasil yang Diharapkan | Hasil Pengujian |
|---|---|---|---|---|
| 1 | Import file Excel dataset (header baris 5) | Dataset_Prioritas_Jalan_PUPR_Padang.xlsx | Header terdeteksi otomatis di baris 5, tampil pratinjau | Sesuai |
| 2 | Import dengan opsi "header mulai dari baris" | header_row = 5 | File terbaca sesuai baris header yang diisi | Sesuai |
| 3 | Import file berformat salah | laporan.pdf | Muncul pesan "File harus berformat .xlsx atau .csv." | Sesuai |
| 4 | Import file .xlsx palsu | file teks diganti ekstensi .xlsx | Muncul pesan "Isi file bukan dokumen Excel .xlsx yang valid." | Sesuai |
| 5 | Import file > 5 MB | file 6 MB | Muncul pesan ukuran file maksimal | Sesuai |
| 6 | Import file tanpa kolom wajib | file tanpa kolom volume_lalu_lintas | Muncul pesan kolom wajib tidak ditemukan | Sesuai |
| 7 | Import baris dengan nilai kategori tidak valid | tingkat = "Parah", kecamatan = "Kota Antah" | Baris masuk laporan tidak valid beserta alasannya | Sesuai |
| 8 | Import baris dengan data kosong / angka di luar rentang | kode kosong, persentase 500 | Baris masuk laporan tidak valid | Sesuai |
| 9 | Import baris duplikat (dalam file / sudah ada di database) | baris sama 2 kali; dataset yang sama diimport ulang | Baris ditandai duplikat dan tidak disimpan | Sesuai |
| 10 | Konfirmasi simpan | klik "Konfirmasi Simpan" | Hanya baris valid tersimpan, ruas baru otomatis dibuat | Sesuai |
| 11 | Batal import | klik "Batal" | Tidak ada data tersimpan, file sementara dihapus | Sesuai |

## Tabel 4. Pengujian Training Model

| No | Skenario Pengujian | Data Uji | Hasil yang Diharapkan | Hasil Pengujian |
|---|---|---|---|---|
| 1 | Training dengan rasio 80:20 | 100 data berlabel | Model tersimpan; tampil akurasi, precision, recall, F1, confusion matrix | Sesuai (akurasi 85,00%) |
| 2 | Training dengan rasio 70:30 | 100 data berlabel | Data latih 70, data uji 30, evaluasi tampil | Sesuai (akurasi 86,67%) |
| 3 | Training ulang dengan data yang sama | rasio 80:20 dua kali | Hasil evaluasi identik (random_state tetap) | Sesuai |
| 4 | Training dengan data berlabel < 15 | 5 data | Tombol training nonaktif / muncul pesan data terlalu sedikit | Sesuai |
| 5 | Tampilan preprocessing | – | Tampil jumlah missing value, duplikat dihapus, kolom one-hot | Sesuai |
| 6 | Tampilan prior tiap kelas | – | Tampil P(Tinggi), P(Sedang), P(Rendah) | Sesuai |
| 7 | Memilih model aktif dari riwayat | klik "Aktifkan" pada model arsip | Status model berubah menjadi aktif, model lain menjadi arsip | Sesuai |

## Tabel 5. Pengujian Prediksi Prioritas

| No | Skenario Pengujian | Data Uji | Hasil yang Diharapkan | Hasil Pengujian |
|---|---|---|---|---|
| 1 | Prediksi dengan data lengkap kerusakan berat | Aspal, Arteri, Lubang, Berat, Belum Pernah, 60%, 300 m, 20.000 | Hasil "Tinggi", probabilitas tiap kelas, rekomendasi "Segera ditangani" | Sesuai |
| 2 | Prediksi kerusakan ringan | Paving Block, Lingkungan, Retak, Ringan, Pemeliharaan Rutin, 5%, 10 m, 300 | Hasil "Rendah" dengan rekomendasi pemeliharaan rutin | Sesuai |
| 3 | Prediksi dengan field kosong | fungsi jalan tidak dipilih | Form menandai field wajib, prediksi tidak dijalankan | Sesuai |
| 4 | Prediksi dengan angka di luar rentang | persentase 120 | Muncul pesan validasi rentang 0–100 | Sesuai |
| 5 | Prediksi saat belum ada model aktif | – | Tombol nonaktif dan muncul peringatan untuk training | Sesuai |
| 6 | Waktu respons prediksi | data valid | Hasil tampil < 3 detik dengan indikator loading | Sesuai (± 20 ms) |
| 7 | Hasil prediksi tersimpan | – | Muncul di riwayat dashboard dan laporan hasil prediksi | Sesuai |
| 8 | Prediksi per data kerusakan | klik "Prediksi Prioritas Data Ini" | Hasil tersimpan dan terhubung ke data kerusakan | Sesuai |
| 9 | Prediksi massal data belum berlabel | cakupan "belum berlabel" | Semua data tanpa label diprediksi, tampil ringkasan per kelas | Sesuai |
| 10 | Penjelasan perhitungan Naive Bayes | klik "Lihat Perhitungan" | Tampil prior, likelihood tiap atribut, posterior, kesimpulan | Sesuai |

## Tabel 6. Pengujian Laporan

| No | Skenario Pengujian | Data Uji | Hasil yang Diharapkan | Hasil Pengujian |
|---|---|---|---|---|
| 1 | Menampilkan laporan hasil prediksi | – | Tabel hasil prediksi tampil dengan pagination | Sesuai |
| 2 | Filter laporan hasil prediksi | tanggal, prioritas Tinggi, kecamatan | Tabel menampilkan data sesuai filter | Sesuai |
| 3 | Daftar ruas berdasarkan prioritas | – | Urutan Tinggi → Sedang → Rendah, lalu persentase terbesar | Sesuai |
| 4 | Ekspor laporan ke Excel | klik "Ekspor Excel" | File .xlsx terunduh dengan kop Dinas PUPR Kota Padang | Sesuai |
| 5 | Ekspor laporan ke PDF | klik "Ekspor PDF" | File .pdf terunduh dengan kop, tabel, dan kolom tanda tangan | Sesuai |
| 6 | Ekspor dengan filter | prioritas Tinggi → Ekspor PDF | Isi file hanya data sesuai filter | Sesuai |
| 7 | Laporan tanpa data | filter yang tidak cocok | Tabel menampilkan "Tidak ada data" | Sesuai |
