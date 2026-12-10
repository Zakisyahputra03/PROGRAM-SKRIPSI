"""Dashboard ringkasan."""
from flask import Blueprint, redirect, render_template, url_for

from models import kerusakan_repo, model_repo, prediksi_repo, ruas_repo, stats_repo

from .utils import login_required

bp = Blueprint("dashboard", __name__)


@bp.route("/")
def root():
    return redirect(url_for("dashboard.index"))


@bp.route("/dashboard")
@login_required
def index():
    dist = stats_repo.distribusi_prioritas()
    kec = stats_repo.per_kecamatan()
    return render_template(
        "dashboard.html",
        total_ruas=ruas_repo.count(),
        total_kerusakan=kerusakan_repo.count(),
        dist=dist,
        model=model_repo.get_active(),
        chart_kecamatan={"labels": [r["kecamatan"] for r in kec], "data": [int(r["n"]) for r in kec]},
        chart_tahun=stats_repo.per_tahun(2023, 2026),
        terbaru=prediksi_repo.recent(10),
    )
