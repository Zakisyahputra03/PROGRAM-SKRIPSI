"""Akses data tabel_ruas_jalan."""
from .db import Where, execute, fetch_all, fetch_one, insert, like_any, scalar

FIELDS = ["kode_ruas", "nama_ruas", "panjang_ruas", "lebar_jalan", "jenis_permukaan", "fungsi_jalan",
          "kecamatan", "kelurahan", "koordinat_awal", "koordinat_akhir"]

SORTS = {
    "kode": "r.kode_ruas ASC",
    "nama": "r.nama_ruas ASC",
    "kecamatan": "r.kecamatan ASC, r.kode_ruas ASC",
    "terbaru": "r.created_at DESC, r.id_ruas DESC",
}


def _where(f: dict) -> Where:
    w = Where()
    if f.get("q"):
        w.add(like_any(["r.kode_ruas", "r.nama_ruas", "r.kelurahan"]), q=f"%{f['q'].lower()}%")
    if f.get("kecamatan"):
        w.add("r.kecamatan = :kec", kec=f["kecamatan"])
    if f.get("fungsi_jalan"):
        w.add("r.fungsi_jalan = :fj", fj=f["fungsi_jalan"])
    if f.get("jenis_permukaan"):
        w.add("r.jenis_permukaan = :jp", jp=f["jenis_permukaan"])
    return w


def search(filters: dict, page: int, per_page: int):
    w = _where(filters)
    total = int(scalar(f"SELECT COUNT(*) FROM tabel_ruas_jalan r{w.sql()}", w.params) or 0)
    order = SORTS.get(filters.get("sort"), SORTS["kode"])
    rows = fetch_all(
        f"""SELECT r.*, (SELECT COUNT(*) FROM tabel_kerusakan k WHERE k.id_ruas = r.id_ruas) AS jml_kerusakan
            FROM tabel_ruas_jalan r{w.sql()} ORDER BY {order} LIMIT :lim OFFSET :off""",
        {**w.params, "lim": per_page, "off": (page - 1) * per_page})
    return rows, total


def get(id_ruas: int):
    return fetch_one("SELECT * FROM tabel_ruas_jalan WHERE id_ruas = :id", {"id": id_ruas})


def kode_exists(kode: str, exclude_id: int | None = None) -> bool:
    return bool(scalar("SELECT COUNT(*) FROM tabel_ruas_jalan WHERE kode_ruas = :k AND id_ruas <> :x",
                       {"k": kode, "x": exclude_id or 0}))


def options():
    return fetch_all("SELECT id_ruas, kode_ruas, nama_ruas, kecamatan FROM tabel_ruas_jalan ORDER BY kode_ruas")


def create(data: dict) -> int:
    cols = ", ".join(FIELDS)
    vals = ", ".join(f":{c}" for c in FIELDS)
    return insert(f"INSERT INTO tabel_ruas_jalan ({cols}) VALUES ({vals})", {c: data.get(c) for c in FIELDS}, "id_ruas")


def update(id_ruas: int, data: dict) -> int:
    sets = ", ".join(f"{c} = :{c}" for c in FIELDS)
    return execute(f"UPDATE tabel_ruas_jalan SET {sets}, updated_at = CURRENT_TIMESTAMP WHERE id_ruas = :id",
                   {**{c: data.get(c) for c in FIELDS}, "id": id_ruas})


def count_kerusakan(id_ruas: int) -> int:
    return int(scalar("SELECT COUNT(*) FROM tabel_kerusakan WHERE id_ruas = :id", {"id": id_ruas}) or 0)


def delete(id_ruas: int) -> int:
    return execute("DELETE FROM tabel_ruas_jalan WHERE id_ruas = :id", {"id": id_ruas})


def count() -> int:
    return int(scalar("SELECT COUNT(*) FROM tabel_ruas_jalan") or 0)
