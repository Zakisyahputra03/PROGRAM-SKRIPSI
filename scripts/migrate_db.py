"""Tambahkan tabel_file ke database yang SUDAH ADA tanpa menghapus data.

Dipakai untuk database lokal yang dibuat sebelum model & foto disimpan di database.
Aman dijalankan berulang kali.

Pemakaian:
    python scripts/migrate_db.py
"""
import os
import sys

from sqlalchemy import create_engine

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE)

from config import Config  # noqa: E402
from scripts.init_db import run_sql_file  # noqa: E402


def main():
    if Config.is_postgres():
        print("PostgreSQL: tabel_file sudah termasuk di schema_postgres.sql, tidak perlu migrasi.")
        return
    engine = create_engine(Config.database_url(), future=True, connect_args=Config.db_connect_args())
    with engine.begin() as conn:
        n = run_sql_file(conn, os.path.join(BASE, "database", "tabel_file.sql"))
    print(f"Migrasi selesai ({n} perintah). tabel_file siap dipakai di database '{Config.DB_NAME}'.")


if __name__ == "__main__":
    main()
