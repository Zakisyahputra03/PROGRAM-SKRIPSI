"""Query ringkasan untuk dashboard."""
from ml.constants import PRIORITAS

from .db import fetch_all
from .kerusakan_repo import LATEST_PRED_JOIN, PRIORITAS_FINAL

FROM = f"FROM tabel_kerusakan k JOIN tabel_ruas_jalan r ON r.id_ruas = k.id_ruas {LATEST_PRED_JOIN}"


def distribusi_prioritas() -> dict:
    rows = fetch_all(f"SELECT {PRIORITAS_FINAL} AS p, COUNT(*) AS n {FROM} GROUP BY p")
    out = {p: 0 for p in PRIORITAS}
    out["Belum"] = 0
    for r in rows:
        out[r["p"] if r["p"] in PRIORITAS else "Belum"] += int(r["n"])
    return out


def per_kecamatan() -> list[dict]:
    return fetch_all(
        f"SELECT r.kecamatan, COUNT(*) AS n, "
        f"SUM(CASE WHEN {PRIORITAS_FINAL} = 'Tinggi' THEN 1 ELSE 0 END) AS tinggi {FROM} GROUP BY r.kecamatan ORDER BY n DESC, r.kecamatan")


def per_tahun(tahun_awal: int = 2023, tahun_akhir: int = 2026) -> dict:
    rows = fetch_all(
        f"SELECT EXTRACT(YEAR FROM k.tanggal_survei) AS th, {PRIORITAS_FINAL} AS p, COUNT(*) AS n {FROM} "
        "WHERE EXTRACT(YEAR FROM k.tanggal_survei) BETWEEN :a AND :b GROUP BY th, p",
        {"a": tahun_awal, "b": tahun_akhir})
    years = list(range(tahun_awal, tahun_akhir + 1))
    data = {p: [0] * len(years) for p in PRIORITAS + ["Belum"]}
    for r in rows:
        key = r["p"] if r["p"] in PRIORITAS else "Belum"
        data[key][years.index(int(r["th"]))] += int(r["n"])
    return {"tahun": years, "data": data}
