"""CRUD data ruas jalan."""
from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for
from sqlalchemy.exc import IntegrityError

from ml.constants import FUNGSI_JALAN, JENIS_PERMUKAAN, KECAMATAN
from models import kerusakan_repo, ruas_repo

from .utils import Pagination, admin_required, filters_from_args, form_choice, form_number, form_str, get_page, login_required

bp = Blueprint("ruas", __name__, url_prefix="/ruas")

KOORDINAT_RE = r"-?\d{1,2}(\.\d+)?\s*,\s*-?\d{1,3}(\.\d+)?"


def _read_form(errors: list) -> dict:
    data = {
        "kode_ruas": form_str("kode_ruas", errors, "Kode ruas", max_len=20,
                              pattern=r"[A-Za-z0-9][A-Za-z0-9\-_.]{0,19}",
                              pattern_msg="Kode ruas hanya boleh huruf, angka, dan tanda hubung."),
        "nama_ruas": form_str("nama_ruas", errors, "Nama ruas", max_len=150),
        "panjang_ruas": form_number("panjang_ruas", errors, "Panjang ruas", 0, 100000, required=False),
        "lebar_jalan": form_number("lebar_jalan", errors, "Lebar jalan", 0, 100, required=False),
        "jenis_permukaan": form_choice("jenis_permukaan", JENIS_PERMUKAAN, errors, "Jenis permukaan"),
        "fungsi_jalan": form_choice("fungsi_jalan", FUNGSI_JALAN, errors, "Fungsi jalan"),
        "kecamatan": form_choice("kecamatan", KECAMATAN, errors, "Kecamatan"),
        "kelurahan": form_str("kelurahan", errors, "Kelurahan", required=False, max_len=50),
        "koordinat_awal": form_str("koordinat_awal", errors, "Koordinat awal", required=False, max_len=50,
                                   pattern=KOORDINAT_RE, pattern_msg="Koordinat awal harus format lat,lng."),
        "koordinat_akhir": form_str("koordinat_akhir", errors, "Koordinat akhir", required=False, max_len=50,
                                    pattern=KOORDINAT_RE, pattern_msg="Koordinat akhir harus format lat,lng."),
    }
    if data["kode_ruas"]:
        data["kode_ruas"] = data["kode_ruas"].upper()
    return data


@bp.route("/")
@login_required
def index():
    f = filters_from_args(["q", "kecamatan", "fungsi_jalan", "jenis_permukaan", "sort"])
    page, per = get_page(), current_app.config["PER_PAGE"]
    rows, total = ruas_repo.search(f, page, per)
    return render_template("ruas/index.html", rows=rows, f=f, pg=Pagination(page, per, total, f))


@bp.route("/tambah", methods=["GET", "POST"])
@login_required
def tambah():
    data = {}
    if request.method == "POST":
        errors = []
        data = _read_form(errors)
        if data.get("kode_ruas") and ruas_repo.kode_exists(data["kode_ruas"]):
            errors.append("Kode ruas sudah terdaftar.")
        if not errors:
            try:
                ruas_repo.create(data)
                flash(f"Ruas {data['kode_ruas']} berhasil ditambahkan.", "success")
                return redirect(url_for("ruas.index"))
            except IntegrityError:
                errors.append("Kode ruas sudah terdaftar.")
        for e in errors:
            flash(e, "danger")
    return render_template("ruas/form.html", data=data, mode="tambah")


@bp.route("/<int:id_ruas>")
@login_required
def detail(id_ruas):
    row = ruas_repo.get(id_ruas) or abort(404)
    kerusakan, _ = kerusakan_repo.search({"id_ruas": id_ruas}, None, None)
    return render_template("ruas/detail.html", r=row, kerusakan=kerusakan)


@bp.route("/<int:id_ruas>/edit", methods=["GET", "POST"])
@login_required
def edit(id_ruas):
    row = ruas_repo.get(id_ruas) or abort(404)
    data = row
    if request.method == "POST":
        errors = []
        data = _read_form(errors)
        if data.get("kode_ruas") and ruas_repo.kode_exists(data["kode_ruas"], exclude_id=id_ruas):
            errors.append("Kode ruas sudah dipakai ruas lain.")
        if not errors:
            ruas_repo.update(id_ruas, data)
            flash("Data ruas berhasil diperbarui.", "success")
            return redirect(url_for("ruas.index"))
        for e in errors:
            flash(e, "danger")
        data["id_ruas"] = id_ruas
    return render_template("ruas/form.html", data=data, mode="edit")


@bp.route("/<int:id_ruas>/hapus", methods=["POST"])
@admin_required
def hapus(id_ruas):
    row = ruas_repo.get(id_ruas) or abort(404)
    n = ruas_repo.count_kerusakan(id_ruas)
    if n:
        flash(f"Ruas {row['kode_ruas']} tidak dapat dihapus karena masih memiliki {n} data kerusakan. "
              "Hapus data kerusakannya terlebih dahulu.", "danger")
    else:
        ruas_repo.delete(id_ruas)
        current_app.logger.info("Ruas %s dihapus", row["kode_ruas"])
        flash(f"Ruas {row['kode_ruas']} berhasil dihapus.", "success")
    return redirect(url_for("ruas.index"))
