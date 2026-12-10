"""Training model Gaussian Naive Bayes (khusus admin)."""
from collections import Counter

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for

from ml.constants import PRIORITAS
from ml.trainer import SPLIT_OPTIONS
from models import kerusakan_repo, model_repo

from .utils import admin_required, current_user_id, form_choice, form_str

bp = Blueprint("training", __name__, url_prefix="/training")


@bp.route("/")
@admin_required
def index():
    rows = kerusakan_repo.training_rows()
    dist = Counter(r["prioritas"] for r in rows)
    return render_template("training/index.html", jumlah=len(rows),
                           distribusi={p: dist.get(p, 0) for p in PRIORITAS},
                           belum_berlabel=kerusakan_repo.count("WHERE k.prioritas IS NULL"),
                           models=model_repo.list_all(), rasio_opsi=list(SPLIT_OPTIONS))


@bp.route("/latih", methods=["POST"])
@admin_required
def latih():
    errors = []
    rasio = form_choice("rasio", list(SPLIT_OPTIONS), errors, "Rasio pembagian data")
    nama = form_str("nama_model", errors, "Nama model", required=False, max_len=100)
    desk = form_str("deskripsi", errors, "Deskripsi", required=False, max_len=500)
    aktifkan = request.form.get("aktifkan") == "1"
    if errors:
        for e in errors:
            flash(e, "danger")
        return redirect(url_for("training.index"))
    nama = nama or f"GaussianNB {rasio}"
    try:
        id_model, hasil = model_repo.train_and_store(rasio, nama, desk, current_user_id(), aktifkan)
    except ValueError as e:
        flash(f"Training gagal: {e}", "danger")
        return redirect(url_for("training.index"))
    except Exception:
        current_app.logger.exception("Training gagal")
        flash("Training gagal karena kesalahan sistem. Periksa log aplikasi.", "danger")
        return redirect(url_for("training.index"))
    flash(f"Training selesai. Akurasi data uji: {hasil['accuracy'] * 100:.2f}%"
          + (" — model dijadikan model aktif." if aktifkan else "."), "success")
    return redirect(url_for("training.detail", id_model=id_model))


@bp.route("/<int:id_model>")
@admin_required
def detail(id_model):
    m = model_repo.get(id_model) or abort(404)
    return render_template("training/detail.html", m=m, d=m["detail_training"], cm=m["confusion_matrix"])


@bp.route("/<int:id_model>/aktifkan", methods=["POST"])
@admin_required
def aktifkan(id_model):
    m = model_repo.get(id_model) or abort(404)
    try:
        model_repo.load_model_bundle(m)
    except Exception as e:  # noqa: BLE001
        flash(f"Model tidak dapat diaktifkan: {e}", "danger")
        return redirect(url_for("training.index"))
    model_repo.set_active(id_model)
    current_app.logger.info("Model #%s diaktifkan", id_model)
    flash(f"Model '{m['nama_model']}' sekarang menjadi model aktif.", "success")
    return redirect(url_for("training.index"))
