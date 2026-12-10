"""Akses data tabel_hasil_prediksi."""
import json
from datetime import date, timedelta

from sqlalchemy import text

from .db import Where, fetch_all, fetch_one, insert_tx, like_any, scalar, transaction

BASE_SELECT = """
SELECT h.*, m.nama_model, u.nama_lengkap AS nama_user,
       r.kode_ruas, r.nama_ruas, r.kecamatan, k.tanggal_survei, k.prioritas AS prioritas_aktual
FROM tabel_hasil_prediksi h
JOIN tabel_model m ON m.id_model = h.id_model
LEFT JOIN tabel_user u ON u.id_user = h.id_user
LEFT JOIN tabel_kerusakan k ON k.id_kerusakan = h.id_kerusakan
LEFT JOIN tabel_ruas_jalan r ON r.id_ruas = k.id_ruas
"""


def _params(id_kerusakan, id_model, data, hasil, id_user, keterangan):
    p = hasil["probabilitas"]
    return {"idk": id_kerusakan, "idm": id_model, "inp": json.dumps(data), "pp": hasil["prioritas"],
            "pt": round(p["Tinggi"], 6), "ps": round(p["Sedang"], 6), "pr": round(p["Rendah"], 6),
            "u": id_user, "ket": (keterangan or None) and keterangan[:255]}


INSERT_SQL = (
    "INSERT INTO tabel_hasil_prediksi (id_kerusakan, id_model, input_data, prioritas_prediksi, "
    "probabilitas_tinggi, probabilitas_sedang, probabilitas_rendah, id_user, keterangan) "
    "VALUES (:idk, :idm, :inp, :pp, :pt, :ps, :pr, :u, :ket)")


def insert(id_kerusakan, id_model, data, hasil, id_user, keterangan=None) -> int:
    with transaction() as tx:
        return insert_tx(tx, INSERT_SQL, _params(id_kerusakan, id_model, data, hasil, id_user, keterangan),
                         "id_prediksi")


def insert_many(items: list[tuple], id_model, id_user, keterangan) -> int:
    """items: list (id_kerusakan, data_fitur, hasil_prediksi)."""
    if not items:
        return 0
    with transaction() as tx:
        tx.execute(text(INSERT_SQL), [_params(i, id_model, d, h, id_user, keterangan) for i, d, h in items])
    return len(items)


def get(id_prediksi: int):
    row = fetch_one(BASE_SELECT + " WHERE h.id_prediksi = :id", {"id": id_prediksi})
    if row:
        row["input"] = json.loads(row["input_data"])
    return row


def build_where(f: dict) -> Where:
    w = Where()
    if f.get("dari"):
        w.add("h.tanggal_prediksi >= :dari", dari=f["dari"])
    if f.get("sampai"):
        # sampai tanggal tsb. (inklusif) = sebelum hari berikutnya
        w.add("h.tanggal_prediksi < :sampai", sampai=date.fromisoformat(f["sampai"]) + timedelta(days=1))
    if f.get("prioritas"):
        w.add("h.prioritas_prediksi = :pp", pp=f["prioritas"])
    if f.get("kecamatan"):
        w.add("r.kecamatan = :kec", kec=f["kecamatan"])
    if f.get("sumber") == "manual":
        w.add("h.id_kerusakan IS NULL")
    elif f.get("sumber") == "data":
        w.add("h.id_kerusakan IS NOT NULL")
    if f.get("id_model"):
        w.add("h.id_model = :idm", idm=int(f["id_model"]))
    if f.get("q"):
        w.add(like_any(["r.kode_ruas", "r.nama_ruas", "h.keterangan"]), q=f"%{f['q'].lower()}%")
    return w


def search(filters: dict, page: int | None, per_page: int | None):
    w = build_where(filters)
    total = int(scalar(
        "SELECT COUNT(*) FROM tabel_hasil_prediksi h LEFT JOIN tabel_kerusakan k ON k.id_kerusakan = h.id_kerusakan "
        "LEFT JOIN tabel_ruas_jalan r ON r.id_ruas = k.id_ruas" + w.sql(), w.params) or 0)
    sql = BASE_SELECT + w.sql() + " ORDER BY h.tanggal_prediksi DESC, h.id_prediksi DESC"
    params = dict(w.params)
    if page and per_page:
        sql += " LIMIT :lim OFFSET :off"
        params.update(lim=per_page, off=(page - 1) * per_page)
    rows = fetch_all(sql, params)
    for r in rows:
        r["input"] = json.loads(r["input_data"])
    return rows, total


def recent(limit: int = 10):
    rows, _ = search({}, 1, limit)
    return rows


def by_kerusakan(id_kerusakan: int):
    return fetch_all(BASE_SELECT + " WHERE h.id_kerusakan = :id ORDER BY h.id_prediksi DESC", {"id": id_kerusakan})
