"""Laporan hasil prediksi dan daftar prioritas ruas + ekspor Excel/PDF."""
from datetime import datetime

from flask import Blueprint, abort, current_app, render_template, request, send_file

from ml.constants import KECAMATAN, PRIORITAS, REKOMENDASI
from models import kerusakan_repo, model_repo, prediksi_repo

from .export_utils import to_excel, to_pdf
from .utils import Pagination, filters_from_args, get_page, login_required

bp = Blueprint("laporan", __name__, url_prefix="/laporan")
HASIL_KEYS = ["dari", "sampai", "prioritas", "kecamatan", "sumber", "id_model", "q"]
PRIORITAS_KEYS = ["tahun", "kecamatan", "prioritas_final", "q"]
MAX_EXPORT = 5000
REKOMENDASI_SINGKAT = {"Tinggi": "Segera ditangani", "Sedang": "Rencana penanganan berikutnya",
                       "Rendah": "Pemeliharaan rutin / pemantauan"}


def _valid_date(s):
    try:
        return datetime.strptime(s, "%Y-%m-%d").strftime("%Y-%m-%d") if s else ""
    except ValueError:
        return ""


def _hasil_filters():
    f = filters_from_args(HASIL_KEYS)
    f["dari"], f["sampai"] = _valid_date(f["dari"]), _valid_date(f["sampai"])
    if f["prioritas"] not in PRIORITAS:
        f["prioritas"] = ""
    if not f["id_model"].isdigit():
        f["id_model"] = ""
    return f


def _prioritas_filters():
    f = filters_from_args(PRIORITAS_KEYS)
    if f["prioritas_final"] not in PRIORITAS:
        f["prioritas_final"] = ""
    if not f["tahun"].isdigit():
        f["tahun"] = ""
    f["sort"] = "prioritas"
    return f


def _filter_text(f: dict, names: dict) -> str:
    parts = [f"{names[k]}: {v}" for k, v in f.items() if v and k in names]
    return "Filter: " + (", ".join(parts) if parts else "semua data")


def _fmt_pct(x):
    return f"{float(x) * 100:.2f}%"


@bp.route("/hasil")
@login_required
def hasil():
    f = _hasil_filters()
    page, per = get_page(), current_app.config["PER_PAGE"]
    rows, total = prediksi_repo.search(f, page, per)
    return render_template("laporan/hasil.html", rows=rows, f=f, pg=Pagination(page, per, total, f),
                           kecamatan=KECAMATAN, models=model_repo.list_all())


@bp.route("/hasil/export/<fmt>")
@login_required
def hasil_export(fmt):
    if fmt not in ("xlsx", "pdf"):
        abort(404)
    f = _hasil_filters()
    rows, _ = prediksi_repo.search(f, 1, MAX_EXPORT)
    headers = ["No", "Tanggal Prediksi", "Kode Ruas", "Nama Ruas", "Kecamatan", "Tingkat Kerusakan",
               "Persentase (%)", "Prioritas Prediksi", "P(Tinggi)", "P(Sedang)", "P(Rendah)", "Model", "Petugas"]
    data = []
    for i, r in enumerate(rows, start=1):
        inp = r["input"]
        data.append([i, r["tanggal_prediksi"].strftime("%d-%m-%Y %H:%M"), r["kode_ruas"] or "Manual",
                     r["nama_ruas"] or (r["keterangan"] or "-"), r["kecamatan"] or "-",
                     inp.get("tingkat_kerusakan"), inp.get("persentase_kerusakan"), r["prioritas_prediksi"],
                     _fmt_pct(r["probabilitas_tinggi"]), _fmt_pct(r["probabilitas_sedang"]),
                     _fmt_pct(r["probabilitas_rendah"]), r["nama_model"], r["nama_user"] or "-"])
    ftxt = _filter_text(f, {"dari": "Dari", "sampai": "Sampai", "prioritas": "Prioritas",
                            "kecamatan": "Kecamatan", "sumber": "Sumber", "q": "Cari"})
    title = "Laporan Hasil Prediksi Prioritas Penanganan Jalan"
    stamp = datetime.now().strftime("%Y%m%d_%H%M")
    if fmt == "xlsx":
        buf = to_excel(title, ftxt, headers, data, [5, 17, 13, 32, 18, 12, 11, 12, 10, 10, 10, 22, 18])
        return send_file(buf, as_attachment=True, download_name=f"hasil_prediksi_{stamp}.xlsx",
                         mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    buf = to_pdf(title, ftxt, headers, data, [0.8, 2.3, 2.0, 4.4, 2.3, 1.7, 1.5, 1.7, 1.5, 1.5, 1.5, 2.8, 2.6])
    return send_file(buf, as_attachment=True, download_name=f"hasil_prediksi_{stamp}.pdf",
                     mimetype="application/pdf")


@bp.route("/prioritas")
@login_required
def prioritas():
    f = _prioritas_filters()
    page, per = get_page(), current_app.config["PER_PAGE"]
    rows, total = kerusakan_repo.search(f, page, per)
    return render_template("laporan/prioritas.html", rows=rows, f=f, pg=Pagination(page, per, total, f),
                           kecamatan=KECAMATAN, years=kerusakan_repo.years(), rekomendasi=REKOMENDASI_SINGKAT)


@bp.route("/prioritas/export/<fmt>")
@login_required
def prioritas_export(fmt):
    if fmt not in ("xlsx", "pdf"):
        abort(404)
    f = _prioritas_filters()
    rows, _ = kerusakan_repo.search(f, 1, MAX_EXPORT)
    headers = ["No", "Kode Ruas", "Nama Ruas", "Kecamatan", "Tgl Survei", "Jenis Kerusakan", "Tingkat",
               "Persentase (%)", "Volume LL (kend/hari)", "Prioritas", "Sumber", "Rekomendasi"]
    data = []
    for i, r in enumerate(rows, start=1):
        pf = r["prioritas_final"]
        data.append([i, r["kode_ruas"], r["nama_ruas"], r["kecamatan"], r["tanggal_survei"].strftime("%d-%m-%Y"),
                     r["jenis_kerusakan"], r["tingkat_kerusakan"], float(r["persentase_kerusakan"]),
                     int(r["volume_lalu_lintas"]), pf or "Belum ada", r["sumber_prioritas"] or "-",
                     REKOMENDASI_SINGKAT.get(pf, "Perlu diprediksi")])
    ftxt = _filter_text(f, {"tahun": "Tahun", "kecamatan": "Kecamatan", "prioritas_final": "Prioritas", "q": "Cari"})
    title = "Daftar Ruas Jalan Berdasarkan Prioritas Penanganan"
    stamp = datetime.now().strftime("%Y%m%d_%H%M")
    if fmt == "xlsx":
        buf = to_excel(title, ftxt, headers, data, [5, 13, 32, 18, 12, 14, 10, 12, 14, 11, 10, 28])
        return send_file(buf, as_attachment=True, download_name=f"prioritas_ruas_{stamp}.xlsx",
                         mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    buf = to_pdf(title, ftxt, headers, data, [0.8, 2.1, 4.8, 2.5, 1.8, 2.0, 1.6, 1.7, 2.0, 1.6, 1.6, 4.2])
    return send_file(buf, as_attachment=True, download_name=f"prioritas_ruas_{stamp}.pdf",
                     mimetype="application/pdf")
