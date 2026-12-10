"""CRUD data kerusakan (terhubung ke ruas jalan) + foto dokumentasi."""
import os

from flask import (Blueprint, Response, abort, current_app, flash, redirect, render_template, request,
                   send_from_directory, url_for)

from ml.constants import (JENIS_KERUSAKAN, KECAMATAN, NUMERIC_FEATURES, PRIORITAS, RIWAYAT_PENANGANAN,
                          TINGKAT_KERUSAKAN)
from models import file_repo, kerusakan_repo, prediksi_repo, ruas_repo

from .utils import (Pagination, admin_required, current_user_id, filters_from_args, form_choice, form_date,
                    form_number, form_str, get_page, login_required, remove_image, save_image, validate_image)

bp = Blueprint("kerusakan", __name__, url_prefix="/kerusakan")
FILTER_KEYS = ["q", "tahun", "kecamatan", "tingkat", "jenis", "prioritas", "sort"]


def _read_form(errors: list) -> dict:
    ruas_ids = {r["id_ruas"] for r in ruas_repo.options()}
    raw_id = request.form.get("id_ruas", "")
    id_ruas = int(raw_id) if raw_id.isdigit() and int(raw_id) in ruas_ids else None
    if id_ruas is None:
        errors.append("Ruas jalan wajib dipilih dari daftar.")
    p_lo, p_hi = NUMERIC_FEATURES["persentase_kerusakan"]
    l_lo, l_hi = NUMERIC_FEATURES["panjang_kerusakan"]
    v_lo, v_hi = NUMERIC_FEATURES["volume_lalu_lintas"]
    return {
        "id_ruas": id_ruas,
        "tanggal_survei": form_date("tanggal_survei", errors, "Tanggal survei"),
        "jenis_kerusakan": form_choice("jenis_kerusakan", JENIS_KERUSAKAN, errors, "Jenis kerusakan"),
        "tingkat_kerusakan": form_choice("tingkat_kerusakan", TINGKAT_KERUSAKAN, errors, "Tingkat kerusakan"),
        "panjang_kerusakan": form_number("panjang_kerusakan", errors, "Panjang kerusakan", l_lo, l_hi),
        "lebar_kerusakan": form_number("lebar_kerusakan", errors, "Lebar kerusakan", 0, 100, required=False),
        "persentase_kerusakan": form_number("persentase_kerusakan", errors, "Persentase kerusakan", p_lo, p_hi),
        "volume_lalu_lintas": form_number("volume_lalu_lintas", errors, "Volume lalu lintas", v_lo, v_hi, integer=True),
        "riwayat_penanganan": form_choice("riwayat_penanganan", RIWAYAT_PENANGANAN, errors, "Riwayat penanganan"),
        "prioritas": form_choice("prioritas", PRIORITAS, errors, "Prioritas", required=False),
        "keterangan": form_str("keterangan", errors, "Keterangan", required=False, max_len=1000),
    }


def _handle_foto(errors: list):
    f = request.files.get("foto")
    if not f or not f.filename:
        return None, None
    ext = validate_image(f, errors)
    return f, ext


@bp.route("/")
@login_required
def index():
    f = filters_from_args(FILTER_KEYS)
    page, per = get_page(), current_app.config["PER_PAGE"]
    rows, total = kerusakan_repo.search(f, page, per)
    return render_template("kerusakan/index.html", rows=rows, f=f, pg=Pagination(page, per, total, f),
                           years=kerusakan_repo.years(), kecamatan=KECAMATAN)


@bp.route("/tambah", methods=["GET", "POST"])
@login_required
def tambah():
    data = {"id_ruas": request.args.get("id_ruas", type=int)}
    if request.method == "POST":
        errors = []
        data = _read_form(errors)
        foto, ext = _handle_foto(errors)
        if not errors and kerusakan_repo.duplicate_exists(data["id_ruas"], data["tanggal_survei"], data["jenis_kerusakan"]):
            errors.append("Data kerusakan dengan ruas, tanggal survei, dan jenis kerusakan yang sama sudah ada.")
        if not errors:
            data["foto_dokumentasi"] = save_image(foto, ext) if foto else None
            new_id = kerusakan_repo.create(data, current_user_id())
            flash("Data kerusakan berhasil ditambahkan.", "success")
            return redirect(url_for("kerusakan.detail", id_kerusakan=new_id))
        for e in errors:
            flash(e, "danger")
    return render_template("kerusakan/form.html", data=data, mode="tambah", ruas=ruas_repo.options())


@bp.route("/<int:id_kerusakan>")
@login_required
def detail(id_kerusakan):
    row = kerusakan_repo.get(id_kerusakan) or abort(404)
    return render_template("kerusakan/detail.html", k=row, riwayat=prediksi_repo.by_kerusakan(id_kerusakan))


@bp.route("/<int:id_kerusakan>/edit", methods=["GET", "POST"])
@login_required
def edit(id_kerusakan):
    row = kerusakan_repo.get(id_kerusakan) or abort(404)
    data = row
    if request.method == "POST":
        errors = []
        data = _read_form(errors)
        foto, ext = _handle_foto(errors)
        if not errors and kerusakan_repo.duplicate_exists(
                data["id_ruas"], data["tanggal_survei"], data["jenis_kerusakan"], exclude_id=id_kerusakan):
            errors.append("Data kerusakan dengan ruas, tanggal survei, dan jenis kerusakan yang sama sudah ada.")
        if not errors:
            data["foto_dokumentasi"] = row["foto_dokumentasi"]
            if foto:
                data["foto_dokumentasi"] = save_image(foto, ext)
                remove_image(row["foto_dokumentasi"])
            elif request.form.get("hapus_foto") == "1":
                remove_image(row["foto_dokumentasi"])
                data["foto_dokumentasi"] = None
            kerusakan_repo.update(id_kerusakan, data)
            flash("Data kerusakan berhasil diperbarui.", "success")
            return redirect(url_for("kerusakan.detail", id_kerusakan=id_kerusakan))
        for e in errors:
            flash(e, "danger")
        data["id_kerusakan"] = id_kerusakan
        data["foto_dokumentasi"] = row["foto_dokumentasi"]
    return render_template("kerusakan/form.html", data=data, mode="edit", ruas=ruas_repo.options())


@bp.route("/<int:id_kerusakan>/hapus", methods=["POST"])
@admin_required
def hapus(id_kerusakan):
    row = kerusakan_repo.get(id_kerusakan) or abort(404)
    kerusakan_repo.delete(id_kerusakan)
    remove_image(row["foto_dokumentasi"])
    current_app.logger.info("Kerusakan #%s (%s) dihapus", id_kerusakan, row["kode_ruas"])
    flash("Data kerusakan berhasil dihapus beserta riwayat prediksinya.", "success")
    return redirect(url_for("kerusakan.index"))


@bp.route("/foto/<path:filename>")
@login_required
def foto(filename):
    name = os.path.basename(filename)
    f = file_repo.get(name)
    if f:
        resp = Response(f["isi"], mimetype=f["mime_type"])
        resp.headers["Cache-Control"] = "private, max-age=3600"
        return resp
    # foto lama (sebelum pindah ke database) masih berupa file di uploads/foto
    return send_from_directory(current_app.config["FOTO_FOLDER"], name, max_age=3600)
