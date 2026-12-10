"""Akses data tabel_kerusakan (terhubung ke tabel_ruas_jalan)."""
from sqlalchemy import text

from .db import Where, execute, fetch_all, fetch_one, insert, insert_tx, like_any, scalar, transaction

FIELDS = ["id_ruas", "tanggal_survei", "jenis_kerusakan", "tingkat_kerusakan", "panjang_kerusakan",
          "lebar_kerusakan", "persentase_kerusakan", "volume_lalu_lintas", "riwayat_penanganan",
          "prioritas", "foto_dokumentasi", "keterangan"]

# Prediksi terakhir untuk setiap data kerusakan
LATEST_PRED_JOIN = """
LEFT JOIN (
    SELECT hp.id_kerusakan, hp.id_prediksi, hp.prioritas_prediksi, hp.probabilitas_tinggi,
           hp.probabilitas_sedang, hp.probabilitas_rendah, hp.tanggal_prediksi
    FROM tabel_hasil_prediksi hp
    JOIN (SELECT id_kerusakan, MAX(id_prediksi) AS mx FROM tabel_hasil_prediksi
          WHERE id_kerusakan IS NOT NULL GROUP BY id_kerusakan) t ON t.mx = hp.id_prediksi
) lp ON lp.id_kerusakan = k.id_kerusakan
"""

# Prioritas penanganan: label aktual (hasil verifikasi) jika ada, selain itu hasil prediksi terakhir
PRIORITAS_FINAL = "COALESCE(k.prioritas, lp.prioritas_prediksi)"

BASE_SELECT = f"""
SELECT k.*, r.kode_ruas, r.nama_ruas, r.kecamatan, r.kelurahan, r.jenis_permukaan, r.fungsi_jalan,
       lp.id_prediksi, lp.prioritas_prediksi, lp.probabilitas_tinggi, lp.probabilitas_sedang,
       lp.probabilitas_rendah, lp.tanggal_prediksi,
       {PRIORITAS_FINAL} AS prioritas_final,
       CASE WHEN k.prioritas IS NOT NULL THEN 'Aktual'
            WHEN lp.prioritas_prediksi IS NOT NULL THEN 'Prediksi' ELSE NULL END AS sumber_prioritas,
       u.nama_lengkap AS nama_surveyor
FROM tabel_kerusakan k
JOIN tabel_ruas_jalan r ON r.id_ruas = k.id_ruas
LEFT JOIN tabel_user u ON u.id_user = k.id_surveyor
{LATEST_PRED_JOIN}
"""

SORTS = {
    "terbaru": "k.tanggal_survei DESC, k.id_kerusakan DESC",
    "terlama": "k.tanggal_survei ASC, k.id_kerusakan ASC",
    "kode": "r.kode_ruas ASC, k.tanggal_survei DESC",
    # Tinggi -> Sedang -> Rendah -> belum ada prioritas
    "prioritas": f"CASE {PRIORITAS_FINAL} WHEN 'Tinggi' THEN 1 WHEN 'Sedang' THEN 2 "
                 "WHEN 'Rendah' THEN 3 ELSE 4 END, "
                 "k.persentase_kerusakan DESC, k.volume_lalu_lintas DESC",
}


def build_where(f: dict) -> Where:
    w = Where()
    if f.get("q"):
        w.add(like_any(["r.kode_ruas", "r.nama_ruas"]), q=f"%{f['q'].lower()}%")
    if f.get("tahun"):
        w.add("EXTRACT(YEAR FROM k.tanggal_survei) = :tahun", tahun=int(f["tahun"]))
    if f.get("kecamatan"):
        w.add("r.kecamatan = :kec", kec=f["kecamatan"])
    if f.get("tingkat"):
        w.add("k.tingkat_kerusakan = :tk", tk=f["tingkat"])
    if f.get("jenis"):
        w.add("k.jenis_kerusakan = :jk", jk=f["jenis"])
    if f.get("prioritas") == "belum":
        w.add("k.prioritas IS NULL")
    elif f.get("prioritas"):
        w.add("k.prioritas = :pr", pr=f["prioritas"])
    if f.get("prioritas_final"):
        w.add(f"{PRIORITAS_FINAL} = :pf", pf=f["prioritas_final"])
    if f.get("id_ruas"):
        w.add("k.id_ruas = :idr", idr=int(f["id_ruas"]))
    return w


def search(filters: dict, page: int | None, per_page: int | None):
    w = build_where(filters)
    total = int(scalar(
        f"SELECT COUNT(*) FROM tabel_kerusakan k JOIN tabel_ruas_jalan r ON r.id_ruas = k.id_ruas "
        f"{LATEST_PRED_JOIN}{w.sql()}", w.params) or 0)
    order = SORTS.get(filters.get("sort"), SORTS["terbaru"])
    sql = f"{BASE_SELECT}{w.sql()} ORDER BY {order}"
    params = dict(w.params)
    if page and per_page:
        sql += " LIMIT :lim OFFSET :off"
        params.update(lim=per_page, off=(page - 1) * per_page)
    return fetch_all(sql, params), total


def get(id_kerusakan: int):
    return fetch_one(f"{BASE_SELECT} WHERE k.id_kerusakan = :id", {"id": id_kerusakan})


def create(data: dict, id_surveyor: int | None) -> int:
    cols = FIELDS + ["id_surveyor"]
    return insert(
        f"INSERT INTO tabel_kerusakan ({', '.join(cols)}) VALUES ({', '.join(':' + c for c in cols)})",
        {**{c: data.get(c) for c in FIELDS}, "id_surveyor": id_surveyor}, "id_kerusakan")


def update(id_kerusakan: int, data: dict) -> int:
    sets = ", ".join(f"{c} = :{c}" for c in FIELDS)
    return execute(f"UPDATE tabel_kerusakan SET {sets} WHERE id_kerusakan = :id",
                   {**{c: data.get(c) for c in FIELDS}, "id": id_kerusakan})


def delete(id_kerusakan: int) -> int:
    return execute("DELETE FROM tabel_kerusakan WHERE id_kerusakan = :id", {"id": id_kerusakan})


def years() -> list[int]:
    return [int(r["th"]) for r in fetch_all(
        "SELECT DISTINCT EXTRACT(YEAR FROM tanggal_survei) AS th FROM tabel_kerusakan ORDER BY th")]


def duplicate_exists(id_ruas, tanggal, jenis, exclude_id=None) -> bool:
    return bool(scalar(
        "SELECT COUNT(*) FROM tabel_kerusakan WHERE id_ruas = :r AND tanggal_survei = :t "
        "AND jenis_kerusakan = :j AND id_kerusakan <> :x",
        {"r": id_ruas, "t": tanggal, "j": jenis, "x": exclude_id or 0}))


def existing_keys() -> set:
    rows = fetch_all(
        "SELECT r.kode_ruas, k.tanggal_survei, k.jenis_kerusakan FROM tabel_kerusakan k "
        "JOIN tabel_ruas_jalan r ON r.id_ruas = k.id_ruas")
    return {(r["kode_ruas"].upper(), r["tanggal_survei"].isoformat(), r["jenis_kerusakan"]) for r in rows}


FEATURE_SELECT = """
SELECT k.id_kerusakan, r.jenis_permukaan, r.fungsi_jalan, k.jenis_kerusakan, k.tingkat_kerusakan,
       k.riwayat_penanganan, k.persentase_kerusakan, k.panjang_kerusakan, k.volume_lalu_lintas, k.prioritas
FROM tabel_kerusakan k JOIN tabel_ruas_jalan r ON r.id_ruas = k.id_ruas
"""


def _as_feature(row: dict | None) -> dict | None:
    """Konversi DECIMAL dari database menjadi float/int untuk model."""
    if row is None:
        return None
    row["persentase_kerusakan"] = float(row["persentase_kerusakan"])
    row["panjang_kerusakan"] = float(row["panjang_kerusakan"])
    row["volume_lalu_lintas"] = int(row["volume_lalu_lintas"])
    return row


def training_rows() -> list[dict]:
    return [_as_feature(r) for r in fetch_all(
        FEATURE_SELECT + " WHERE k.prioritas IS NOT NULL ORDER BY k.id_kerusakan")]


def rows_for_prediction(scope: str) -> list[dict]:
    where = " WHERE k.prioritas IS NULL" if scope == "belum_berlabel" else ""
    return [_as_feature(r) for r in fetch_all(FEATURE_SELECT + where + " ORDER BY k.id_kerusakan")]


def feature_row(id_kerusakan: int):
    return _as_feature(fetch_one(FEATURE_SELECT + " WHERE k.id_kerusakan = :id", {"id": id_kerusakan}))


def count(where: str = "") -> int:
    return int(scalar(f"SELECT COUNT(*) FROM tabel_kerusakan k {where}") or 0)


def import_rows(rows: list[dict], id_user: int | None) -> dict:
    """Simpan baris import dalam satu transaksi. Ruas baru dibuat bila kode_ruas belum ada."""
    ruas_baru = kerusakan_baru = 0
    with transaction() as tx:
        cache: dict[str, int] = {}
        for r in rows:
            kode = r["kode_ruas"]
            if kode not in cache:
                found = tx.execute(text("SELECT id_ruas FROM tabel_ruas_jalan WHERE kode_ruas = :k"),
                                   {"k": kode}).scalar()
                if found is None:
                    found = insert_tx(
                        tx,
                        "INSERT INTO tabel_ruas_jalan (kode_ruas, nama_ruas, jenis_permukaan, fungsi_jalan, kecamatan) "
                        "VALUES (:k, :n, :jp, :fj, :kec)",
                        {"k": kode, "n": r["nama_ruas"], "jp": r["jenis_permukaan"],
                         "fj": r["fungsi_jalan"], "kec": r["kecamatan"]}, "id_ruas")
                    ruas_baru += 1
                cache[kode] = found
            tx.execute(text(
                "INSERT INTO tabel_kerusakan (id_ruas, tanggal_survei, jenis_kerusakan, tingkat_kerusakan, "
                "panjang_kerusakan, persentase_kerusakan, volume_lalu_lintas, riwayat_penanganan, prioritas, "
                "keterangan, id_surveyor) VALUES (:id_ruas, :tgl, :jk, :tk, :pk, :pp, :vl, :rp, :pr, :ket, :u)"),
                {"id_ruas": cache[kode], "tgl": r["tanggal_survei"], "jk": r["jenis_kerusakan"],
                 "tk": r["tingkat_kerusakan"], "pk": r["panjang_kerusakan"], "pp": r["persentase_kerusakan"],
                 "vl": r["volume_lalu_lintas"], "rp": r["riwayat_penanganan"], "pr": r.get("prioritas"),
                 "ket": "Import data", "u": id_user})
            kerusakan_baru += 1
    return {"ruas_baru": ruas_baru, "kerusakan_baru": kerusakan_baru}
