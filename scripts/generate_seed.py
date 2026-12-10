"""Buat database/seed.sql dari file dataset Excel.

Pemakaian:
    python scripts/generate_seed.py [path_dataset.xlsx]
"""
import os
import sys

import bcrypt

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE)

from ml.preprocessing import read_dataset, validate_records  # noqa: E402


def q(v):
    """Literal SQL aman (hanya untuk membuat file seed statis)."""
    if v is None:
        return "NULL"
    if isinstance(v, (int, float)):
        return repr(v)
    s = str(v).replace("\\", "\\\\").replace("'", "''")
    return f"'{s}'"


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(BASE, "data", "Dataset_Prioritas_Jalan_PUPR_Padang.xlsx")
    df, header = read_dataset(src, os.path.basename(src))
    valid, invalid = validate_records(df)
    if invalid:
        print("Baris tidak valid dilewati:", invalid)

    users = [
        ("admin", "admin123", "Administrator SIPRIJA", "admin@siprija.local", "admin"),
        ("petugas", "petugas123", "Petugas Survei", "petugas@siprija.local", "user"),
    ]
    lines = [
        "-- Seed data SIPRIJA (dibuat otomatis oleh scripts/generate_seed.py)",
        f"-- Sumber: {os.path.basename(src)} (header baris {header}, {len(valid)} data)",
        "USE siprija;",
        "SET NAMES utf8mb4;",
        "",
        "-- Akun awal (WAJIB ganti password saat login pertama)",
        "--   admin / admin123   (role admin)",
        "--   petugas / petugas123 (role user)",
    ]
    for u, pw, nama, email, role in users:
        h = bcrypt.hashpw(pw.encode(), bcrypt.gensalt(rounds=12)).decode()
        lines.append(
            "INSERT INTO tabel_user (username, password_hash, nama_lengkap, email, role, wajib_ganti_password) "
            f"VALUES ({q(u)}, {q(h)}, {q(nama)}, {q(email)}, {q(role)}, 1);")

    lines += ["", "-- Ruas jalan"]
    seen = set()
    for r in valid:
        if r["kode_ruas"] in seen:
            continue
        seen.add(r["kode_ruas"])
        lines.append(
            "INSERT INTO tabel_ruas_jalan (kode_ruas, nama_ruas, jenis_permukaan, fungsi_jalan, kecamatan) VALUES "
            f"({q(r['kode_ruas'])}, {q(r['nama_ruas'])}, {q(r['jenis_permukaan'])}, {q(r['fungsi_jalan'])}, {q(r['kecamatan'])});")

    lines += ["", "-- Data kerusakan (berlabel)"]
    for r in valid:
        lines.append(
            "INSERT INTO tabel_kerusakan (id_ruas, tanggal_survei, jenis_kerusakan, tingkat_kerusakan, "
            "panjang_kerusakan, persentase_kerusakan, volume_lalu_lintas, riwayat_penanganan, prioritas) "
            f"SELECT id_ruas, {q(r['tanggal_survei'])}, {q(r['jenis_kerusakan'])}, {q(r['tingkat_kerusakan'])}, "
            f"{q(r['panjang_kerusakan'])}, {q(r['persentase_kerusakan'])}, {q(r['volume_lalu_lintas'])}, "
            f"{q(r['riwayat_penanganan'])}, {q(r['prioritas'])} FROM tabel_ruas_jalan WHERE kode_ruas = {q(r['kode_ruas'])};")

    out = os.path.join(BASE, "database", "seed.sql")
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    print(f"OK: {out} ({len(seen)} ruas, {len(valid)} kerusakan, {len(users)} user)")


if __name__ == "__main__":
    main()
