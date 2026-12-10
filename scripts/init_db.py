"""Inisialisasi database: jalankan schema.sql + seed.sql, lalu (opsional) latih model awal.

Pemakaian:
    python scripts/init_db.py            # buat ulang tabel + seed data
    python scripts/init_db.py --train    # + latih model awal (80:20) dan jadikan aktif

PERINGATAN: schema.sql menghapus (DROP) tabel lama.
"""
import os
import sys

from sqlalchemy import create_engine, text

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE)

from config import Config  # noqa: E402


def run_sql_file(conn, path):
    with open(path, encoding="utf-8") as f:
        sql = f.read()
    stmt, count = [], 0
    for line in sql.splitlines():
        if line.strip().startswith("--") or not line.strip():
            continue
        stmt.append(line)
        if line.rstrip().endswith(";"):
            conn.exec_driver_sql("\n".join(stmt).replace("%", "%%"))
            stmt, count = [], count + 1
    return count


def main():
    server_url = Config.database_url(with_db=False)
    engine = create_engine(server_url, future=True)
    with engine.begin() as conn:
        n1 = run_sql_file(conn, os.path.join(BASE, "database", "schema.sql"))
        n2 = run_sql_file(conn, os.path.join(BASE, "database", "seed.sql"))
    print(f"Schema: {n1} perintah, Seed: {n2} perintah dijalankan.")

    if "--train" in sys.argv:
        from app import create_app
        from models import model_repo
        app = create_app()
        with app.app_context():
            id_model, hasil = model_repo.train_and_store(
                rasio="80:20", nama="Model Awal GaussianNB 80:20",
                deskripsi="Model awal dari dataset seed", id_user=None, aktifkan=True)
            print(f"Model #{id_model} dilatih. Akurasi: {hasil['accuracy']:.4f}")


if __name__ == "__main__":
    main()
