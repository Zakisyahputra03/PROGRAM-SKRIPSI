"""Pemeliharaan data: hitung isi tabel & kosongkan seluruh data operasional (akun pengguna tidak disentuh)."""
from flask import current_app
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from .db import get_engine, scalar

# Urutan aman terhadap foreign key: anak lebih dulu.
TABLES = [
    ("tabel_hasil_prediksi", "Hasil prediksi"),
    ("tabel_model", "Model Naive Bayes"),
    ("tabel_kerusakan", "Data kerusakan"),
    ("tabel_ruas_jalan", "Ruas jalan"),
    ("tabel_file", "File model & foto"),
]
# Kolom ID otomatis tiap tabel (untuk reset penomoran)
ID_COLUMNS = {
    "tabel_hasil_prediksi": "id_prediksi",
    "tabel_model": "id_model",
    "tabel_kerusakan": "id_kerusakan",
    "tabel_ruas_jalan": "id_ruas",
}


def counts() -> list[dict]:
    return [{"tabel": t, "label": label, "jumlah": scalar(f"SELECT COUNT(*) FROM {t}")} for t, label in TABLES]


def reset_all() -> dict:
    """Hapus semua baris di TABLES dalam satu transaksi, lalu reset AUTO_INCREMENT. Return jumlah terhapus."""
    deleted = {}
    with get_engine().begin() as conn:
        for t, _ in TABLES:
            deleted[t] = conn.execute(text(f"DELETE FROM {t}")).rowcount
    # ALTER TABLE memicu implicit commit di MySQL, jadi dijalankan setelah transaksi selesai.
    # Hanya kosmetik (ID mulai dari 1 lagi): jangan menunggu lama bila tabel sedang dipakai koneksi lain.
    try:
        with get_engine().begin() as conn:
            if conn.dialect.name == "postgresql":
                conn.execute(text("SET LOCAL lock_timeout = '5s'"))
                for t, col in ID_COLUMNS.items():
                    conn.execute(text(f"ALTER TABLE {t} ALTER COLUMN {col} RESTART WITH 1"))
            else:
                conn.execute(text("SET SESSION lock_wait_timeout = 5"))
                for t in ID_COLUMNS:
                    conn.execute(text(f"ALTER TABLE {t} AUTO_INCREMENT = 1"))
    except SQLAlchemyError:
        current_app.logger.warning("Reset AUTO_INCREMENT dilewati (tabel sedang dipakai).")
    return deleted
