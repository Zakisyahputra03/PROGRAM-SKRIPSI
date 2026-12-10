"""Pengaturan data (khusus admin): hapus seluruh data operasional."""
import os

from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for

from models import maintenance_repo, user_repo

from .utils import admin_required

bp = Blueprint("pengaturan", __name__, url_prefix="/pengaturan")
KONFIRMASI = "HAPUS SEMUA"


def _clear_folder(folder: str, exts: tuple[str, ...] | None = None) -> int:
    """Hapus file di folder (bukan subfolder, bukan .gitkeep). exts membatasi ekstensi bila diisi."""
    n = 0
    if not os.path.isdir(folder):
        return n
    for name in os.listdir(folder):
        path = os.path.join(folder, name)
        if name.startswith(".") or not os.path.isfile(path):
            continue
        if exts and not name.lower().endswith(exts):
            continue
        try:
            os.remove(path)
            n += 1
        except OSError:
            current_app.logger.warning("Gagal menghapus file %s", path)
    return n


@bp.route("/data")
@admin_required
def data():
    rows = maintenance_repo.counts()
    return render_template("pengaturan/data.html", rows=rows, total=sum(r["jumlah"] for r in rows), konfirmasi=KONFIRMASI)


@bp.route("/data/hapus-semua", methods=["POST"])
@admin_required
def hapus_semua():
    teks = (request.form.get("konfirmasi") or "").strip()
    password = request.form.get("password") or ""
    user = user_repo.get_with_hash(session["user_id"])
    if teks != KONFIRMASI:
        flash(f'Ketik "{KONFIRMASI}" dengan tepat untuk mengonfirmasi.', "danger")
        return redirect(url_for("pengaturan.data"))
    if not user or not user_repo.check_password(password, user["password_hash"]):
        current_app.logger.warning("Hapus semua data ditolak (password salah): %s", session.get("username"))
        flash("Password salah. Data tidak dihapus.", "danger")
        return redirect(url_for("pengaturan.data"))

    deleted = maintenance_repo.reset_all()
    cfg = current_app.config
    files = (_clear_folder(cfg["FOTO_FOLDER"]) + _clear_folder(cfg["MODEL_FOLDER"], (".pkl",))
             + _clear_folder(cfg["IMPORT_FOLDER"]))
    session.pop("import_token", None)

    total = sum(deleted.values())
    current_app.logger.warning("SEMUA DATA DIHAPUS oleh %s: %s, %d file", session.get("username"), deleted, files)
    flash(f"Semua data berhasil dihapus ({total} baris, {files} file). Akun pengguna tetap tersimpan.", "success")
    return redirect(url_for("pengaturan.data"))
