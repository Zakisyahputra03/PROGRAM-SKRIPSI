"""Koneksi database (SQLAlchemy Core).

SEMUA query memakai parameter bernama (:nama) melalui sqlalchemy.text(),
sehingga nilai dari pengguna tidak pernah digabung langsung ke string SQL.

Mendukung MySQL/MariaDB (lokal, XAMPP) dan PostgreSQL (hosting, mis. Supabase).
Query ditulis dengan SQL yang berlaku di keduanya; perbedaan yang tersisa ditangani di sini.
"""
from contextlib import contextmanager

from sqlalchemy import create_engine, text

_engine = None


def init_engine(url: str, connect_args: dict | None = None):
    global _engine
    _engine = create_engine(url, pool_pre_ping=True, pool_recycle=1800, pool_size=5, future=True,
                            connect_args=connect_args or {})
    return _engine


def get_engine():
    if _engine is None:
        raise RuntimeError("Database belum diinisialisasi")
    return _engine


def fetch_all(sql: str, params: dict | None = None) -> list[dict]:
    with get_engine().connect() as conn:
        return [dict(r._mapping) for r in conn.execute(text(sql), params or {})]


def fetch_one(sql: str, params: dict | None = None) -> dict | None:
    with get_engine().connect() as conn:
        row = conn.execute(text(sql), params or {}).first()
        return dict(row._mapping) if row else None


def scalar(sql: str, params: dict | None = None):
    with get_engine().connect() as conn:
        return conn.execute(text(sql), params or {}).scalar()


def is_postgres() -> bool:
    return get_engine().dialect.name == "postgresql"


def insert_tx(conn, sql: str, params: dict, pk: str) -> int:
    """INSERT di dalam transaksi yang sudah ada, return ID baris baru (kolom pk)."""
    if conn.dialect.name == "postgresql":
        return conn.execute(text(f"{sql} RETURNING {pk}"), params).scalar()
    return conn.execute(text(sql), params).lastrowid


def insert(sql: str, params: dict, pk: str) -> int:
    """INSERT satu baris, return ID baris baru (kolom pk)."""
    with get_engine().begin() as conn:
        return insert_tx(conn, sql, params, pk)


def like_any(columns: list[str], param: str = "q") -> str:
    """Pencarian teks tanpa membedakan huruf besar/kecil (MySQL & PostgreSQL).
    Nilai parameter harus sudah huruf kecil, mis. f"%{q.lower()}%"."""
    return "(" + " OR ".join(f"LOWER({c}) LIKE :{param}" for c in columns) + ")"


def execute(sql: str, params: dict | None = None) -> int:
    """Jalankan INSERT/UPDATE/DELETE. Return lastrowid (INSERT MySQL) atau rowcount.
    Untuk INSERT yang butuh ID baru, pakai insert()."""
    with get_engine().begin() as conn:
        res = conn.execute(text(sql), params or {})
        return res.lastrowid if res.lastrowid else res.rowcount


@contextmanager
def transaction():
    """Gunakan: with transaction() as tx: tx.execute(text(...), {...})"""
    with get_engine().begin() as conn:
        yield conn


class Where:
    """Pembangun klausa WHERE dinamis yang tetap berparameter."""

    def __init__(self):
        self.parts: list[str] = []
        self.params: dict = {}

    def add(self, clause: str, **params):
        self.parts.append(clause)
        self.params.update(params)
        return self

    def sql(self) -> str:
        return (" WHERE " + " AND ".join(self.parts)) if self.parts else ""
