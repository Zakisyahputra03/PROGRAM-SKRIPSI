"""Konstanta domain: daftar nilai kategori, rentang numerik, dan fitur model."""

JENIS_PERMUKAAN = ["Aspal", "Beton", "Paving Block"]
FUNGSI_JALAN = ["Arteri", "Kolektor", "Lokal", "Lingkungan"]
JENIS_KERUSAKAN = ["Retak", "Lubang", "Alur", "Amblas", "Bergelombang"]
TINGKAT_KERUSAKAN = ["Ringan", "Sedang", "Berat"]
RIWAYAT_PENANGANAN = ["Belum Pernah", "Pemeliharaan Rutin", "Pemeliharaan Berkala", "Rehabilitasi"]
PRIORITAS = ["Tinggi", "Sedang", "Rendah"]

KECAMATAN = [
    "Bungus Teluk Kabung", "Koto Tangah", "Kuranji", "Lubuk Begalung",
    "Lubuk Kilangan", "Nanggalo", "Padang Barat", "Padang Selatan",
    "Padang Timur", "Padang Utara", "Pauh",
]

# Fitur kategorikal (urutan tetap -> kolom one-hot selalu konsisten)
CATEGORICAL_FEATURES = {
    "jenis_permukaan": JENIS_PERMUKAAN,
    "fungsi_jalan": FUNGSI_JALAN,
    "jenis_kerusakan": JENIS_KERUSAKAN,
    "tingkat_kerusakan": TINGKAT_KERUSAKAN,
    "riwayat_penanganan": RIWAYAT_PENANGANAN,
}

# Fitur numerik: (min, max) yang diizinkan
NUMERIC_FEATURES = {
    "persentase_kerusakan": (0.0, 100.0),
    "panjang_kerusakan": (0.0, 10000.0),
    "volume_lalu_lintas": (0.0, 200000.0),
}

FEATURES = list(CATEGORICAL_FEATURES) + list(NUMERIC_FEATURES)
LABEL = "prioritas"
IDENTITY_COLUMNS = ["kode_ruas", "nama_ruas", "kecamatan", "tanggal_survei"]
REQUIRED_IMPORT_COLUMNS = IDENTITY_COLUMNS + FEATURES  # prioritas opsional

FEATURE_LABELS = {
    "jenis_permukaan": "Jenis Permukaan",
    "fungsi_jalan": "Fungsi Jalan",
    "jenis_kerusakan": "Jenis Kerusakan",
    "tingkat_kerusakan": "Tingkat Kerusakan",
    "riwayat_penanganan": "Riwayat Penanganan",
    "persentase_kerusakan": "Persentase Kerusakan (%)",
    "panjang_kerusakan": "Panjang Kerusakan (m)",
    "volume_lalu_lintas": "Volume Lalu Lintas (kend/hari)",
    "prioritas": "Prioritas",
}

REKOMENDASI = {
    "Tinggi": "Segera ditangani. Ruas masuk daftar penanganan darurat/utama pada tahun anggaran berjalan.",
    "Sedang": "Masuk rencana penanganan setelah ruas berprioritas Tinggi selesai ditangani.",
    "Rendah": "Cukup pemeliharaan rutin dan pemantauan kondisi secara berkala.",
}

RANDOM_STATE = 42
