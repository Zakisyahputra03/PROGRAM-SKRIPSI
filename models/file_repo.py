"""Penyimpanan file (model .pkl & foto dokumentasi) di tabel_file.

File disimpan di database, bukan di disk, supaya tidak hilang di hosting yang disknya
tidak permanen (mis. Render: disk dikosongkan setiap restart/deploy).
"""
from datetime import datetime, timedelta

from .db import execute, fetch_one


def put(nama_file: str, jenis: str, mime_type: str, isi: bytes) -> None:
    execute(
        "INSERT INTO tabel_file (nama_file, jenis, mime_type, ukuran, isi) VALUES (:n, :j, :m, :u, :isi)",
        {"n": nama_file, "j": jenis, "m": mime_type, "u": len(isi), "isi": isi})


def get(nama_file: str) -> dict | None:
    """Return {'mime_type', 'isi'} atau None bila tidak ada."""
    row = fetch_one("SELECT mime_type, isi FROM tabel_file WHERE nama_file = :n", {"n": nama_file})
    if row:
        row["isi"] = bytes(row["isi"])  # PostgreSQL (BYTEA) mengembalikan memoryview
    return row


def delete(nama_file: str) -> int:
    return execute("DELETE FROM tabel_file WHERE nama_file = :n", {"n": nama_file})


def delete_older_than(jenis: str, hours: int) -> int:
    return execute("DELETE FROM tabel_file WHERE jenis = :j AND created_at < :batas",
                   {"j": jenis, "batas": datetime.now() - timedelta(hours=hours)})
