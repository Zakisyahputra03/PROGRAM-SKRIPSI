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


conn_is_postgres = Config.is_postgres()


def _skip_statement(sql: str) -> bool:
    """Lewati CREATE DATABASE / USE di file .sql: database tujuan diambil dari DB_NAME (.env),
    karena di hosting nama database bisa berbeda (mis. 'defaultdb')."""
    head = sql.lstrip().upper()
    if head.startswith("SET NAMES") and conn_is_postgres:
        return True  # khusus MySQL
    return head.startswith("CREATE DATABASE") or head.startswith("USE ")


def run_sql_file(conn, path):
    with open(path, encoding="utf-8") as f:
        sql = f.read()
    stmt, count = [], 0
    for line in sql.splitlines():
        if line.strip().startswith("--") or not line.strip():
            continue
        stmt.append(line)
        if line.rstrip().endswith(";"):
            full = "\n".join(stmt)
            stmt = []
            if _skip_statement(full):
                continue
            conn.exec_driver_sql(full.replace("%", "%%"))
            count += 1
    return count


def ensure_database():
    """Buat database jika belum ada (lokal/XAMPP). Di hosting yang tidak mengizinkan
    CREATE DATABASE, database dibuat lewat panel hosting dan langkah ini dilewati."""
    if Config.is_postgres():
        return  # Supabase/PostgreSQL: database sudah disediakan
    engine = create_engine(Config.database_url(with_db=False), future=True,
                           connect_args=Config.db_connect_args())
    try:
        with engine.begin() as conn:
            conn.exec_driver_sql(
                f"CREATE DATABASE IF NOT EXISTS `{Config.DB_NAME}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
    except Exception as e:  # noqa: BLE001 - tidak punya hak CREATE DATABASE
        print(f"Lewati pembuatan database ({e.__class__.__name__}); memakai database '{Config.DB_NAME}' yang sudah ada.")
    finally:
        engine.dispose()


def main():
    ensure_database()
    engine = create_engine(Config.database_url(), future=True, connect_args=Config.db_connect_args())
    with engine.begin() as conn:
        schema = "schema_postgres.sql" if Config.is_postgres() else "schema.sql"
        n1 = run_sql_file(conn, os.path.join(BASE, "database", schema))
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
