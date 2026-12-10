"""Prediksi prioritas: manual, per data kerusakan, massal, dan penjelasan perhitungan."""
import time
from collections import Counter

from flask import Blueprint, abort, current_app, flash, jsonify, redirect, render_template, request, url_for

from ml.constants import (CATEGORICAL_FEATURES, FEATURE_LABELS, FEATURES, NUMERIC_FEATURES, PRIORITAS,
                          REKOMENDASI)
from ml.predictor import explain, predict_one, predict_records
from ml.preprocessing import validate_input
from models import kerusakan_repo, model_repo, prediksi_repo

from .utils import current_user_id, login_required

bp = Blueprint("prediksi", __name__, url_prefix="/prediksi")


def _active_bundle():
    m = model_repo.get_active()
    if not m:
        return None, None
    return m, model_repo.load_model_bundle(m)


@bp.route("/")
@login_required
def index():
    return render_template("prediksi/form.html", model=model_repo.get_active(),
                           kategori=CATEGORICAL_FEATURES, numerik=NUMERIC_FEATURES, labels=FEATURE_LABELS)


@bp.route("/proses", methods=["POST"])
@login_required
def proses():
    t0 = time.perf_counter()
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify(ok=False, error="Format permintaan tidak valid."), 400
    clean, errors = validate_input({k: payload.get(k) for k in FEATURES})
    keterangan = str(payload.get("keterangan") or "").strip()[:255]
    if errors:
        return jsonify(ok=False, error="Input tidak valid.", detail=errors), 422
    try:
        m, bundle = _active_bundle()
    except FileNotFoundError as e:
        current_app.logger.error("Model aktif tidak dapat dimuat: %s", e)
        return jsonify(ok=False, error="File model aktif tidak ditemukan. Hubungi admin untuk training ulang."), 500
    if not m:
        return jsonify(ok=False, error="Belum ada model aktif. Admin perlu melakukan training terlebih dahulu."), 409
    hasil = predict_one(bundle, clean)
    id_pred = prediksi_repo.insert(None, m["id_model"], clean, hasil, current_user_id(), keterangan or "Prediksi manual")
    ms = (time.perf_counter() - t0) * 1000
    current_app.logger.info("Prediksi #%s: %s (%.0f ms)", id_pred, hasil["prioritas"], ms)
    return jsonify(ok=True, id_prediksi=id_pred, prioritas=hasil["prioritas"], probabilitas=hasil["probabilitas"],
                   rekomendasi=REKOMENDASI[hasil["prioritas"]], model=m["nama_model"], waktu_ms=round(ms),
                   url_penjelasan=url_for("prediksi.penjelasan", id_prediksi=id_pred))


@bp.route("/kerusakan/<int:id_kerusakan>", methods=["POST"])
@login_required
def per_kerusakan(id_kerusakan):
    row = kerusakan_repo.feature_row(id_kerusakan) or abort(404)
    m, bundle = _active_bundle()
    if not m:
        flash("Belum ada model aktif. Lakukan training terlebih dahulu.", "warning")
        return redirect(url_for("kerusakan.detail", id_kerusakan=id_kerusakan))
    data = {k: row[k] for k in FEATURES}
    hasil = predict_one(bundle, data)
    prediksi_repo.insert(id_kerusakan, m["id_model"], data, hasil, current_user_id(), "Prediksi per data kerusakan")
    flash(f"Hasil prediksi: prioritas {hasil['prioritas']} "
          f"({hasil['probabilitas'][hasil['prioritas']] * 100:.1f}%).", "success")
    return redirect(url_for("kerusakan.detail", id_kerusakan=id_kerusakan))


@bp.route("/massal", methods=["GET", "POST"])
@login_required
def massal():
    m = model_repo.get_active()
    hasil_ringkas = None
    if request.method == "POST":
        scope = request.form.get("cakupan", "belum_berlabel")
        if scope not in ("belum_berlabel", "semua"):
            abort(400)
        if not m:
            flash("Belum ada model aktif.", "warning")
            return redirect(url_for("prediksi.massal"))
        rows = kerusakan_repo.rows_for_prediction(scope)
        if not rows:
            flash("Tidak ada data kerusakan yang perlu diprediksi.", "info")
            return redirect(url_for("prediksi.massal"))
        t0 = time.perf_counter()
        bundle = model_repo.load_model_bundle(m)
        data = [{k: r[k] for k in FEATURES} for r in rows]
        preds = predict_records(bundle, data)
        n = prediksi_repo.insert_many(
            [(r["id_kerusakan"], d, p) for r, d, p in zip(rows, data, preds)],
            m["id_model"], current_user_id(),
            "Prediksi massal (" + ("belum berlabel" if scope == "belum_berlabel" else "semua data") + ")")
        dist = Counter(p["prioritas"] for p in preds)
        cocok = sum(1 for r, p in zip(rows, preds) if r["prioritas"] and r["prioritas"] == p["prioritas"])
        berlabel = sum(1 for r in rows if r["prioritas"])
        hasil_ringkas = {"jumlah": n, "distribusi": {p: dist.get(p, 0) for p in PRIORITAS},
                         "berlabel": berlabel, "cocok": cocok,
                         "waktu_ms": round((time.perf_counter() - t0) * 1000)}
        current_app.logger.info("Prediksi massal %s data (%s)", n, scope)
        flash(f"Prediksi massal selesai: {n} data diprediksi.", "success")
    return render_template("prediksi/massal.html", model=m, hasil=hasil_ringkas,
                           jml_belum=kerusakan_repo.count("WHERE k.prioritas IS NULL"),
                           jml_semua=kerusakan_repo.count())


@bp.route("/penjelasan/<int:id_prediksi>")
@login_required
def penjelasan(id_prediksi):
    p = prediksi_repo.get(id_prediksi) or abort(404)
    m = model_repo.get(p["id_model"]) or abort(404)
    try:
        bundle = model_repo.load_model_bundle(m)
    except FileNotFoundError:
        flash("File model untuk prediksi ini sudah tidak tersedia.", "danger")
        return redirect(url_for("laporan.hasil"))
    clean, errors = validate_input(p["input"])
    if errors:
        abort(400)
    e = explain(bundle, clean)
    return render_template("prediksi/penjelasan.html", p=p, m=m, e=e, data=clean, labels=FEATURE_LABELS,
                           rekomendasi=REKOMENDASI)

