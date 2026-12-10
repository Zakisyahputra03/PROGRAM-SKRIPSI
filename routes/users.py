"""Manajemen pengguna (khusus admin)."""
from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, session, url_for

from models import user_repo

from .auth import validate_new_password
from .utils import admin_required, form_choice, form_str

bp = Blueprint("users", __name__, url_prefix="/pengguna")
ROLES = ["admin", "user"]
EMAIL_RE = r"[^@\s]+@[^@\s]+\.[^@\s]+"


@bp.route("/")
@admin_required
def index():
    return render_template("users/index.html", rows=user_repo.list_all())


@bp.route("/tambah", methods=["GET", "POST"])
@admin_required
def tambah():
    data = {}
    if request.method == "POST":
        errors = []
        data = {
            "username": form_str("username", errors, "Username", max_len=50, pattern=r"[A-Za-z0-9_.]{3,50}",
                                 pattern_msg="Username 3-50 karakter: huruf, angka, titik, garis bawah."),
            "nama_lengkap": form_str("nama_lengkap", errors, "Nama lengkap", max_len=100),
            "email": form_str("email", errors, "Email", required=False, max_len=100, pattern=EMAIL_RE),
            "role": form_choice("role", ROLES, errors, "Role"),
        }
        pw = request.form.get("password") or ""
        errors += validate_new_password(pw, request.form.get("konfirmasi") or "", data["username"])
        if data["username"] and user_repo.username_exists(data["username"]):
            errors.append("Username sudah digunakan.")
        if not errors:
            user_repo.create(data["username"], pw, data["nama_lengkap"], data["email"], data["role"], wajib_ganti=True)
            current_app.logger.info("User %s ditambahkan oleh %s", data["username"], session.get("username"))
            flash("Pengguna berhasil ditambahkan. Pengguna wajib mengganti password saat login pertama.", "success")
            return redirect(url_for("users.index"))
        for e in errors:
            flash(e, "danger")
    return render_template("users/form.html", data=data, mode="tambah")


@bp.route("/<int:id_user>/edit", methods=["GET", "POST"])
@admin_required
def edit(id_user):
    row = user_repo.get(id_user) or abort(404)
    data = row
    if request.method == "POST":
        errors = []
        data = {
            "id_user": id_user, "username": row["username"],
            "nama_lengkap": form_str("nama_lengkap", errors, "Nama lengkap", max_len=100),
            "email": form_str("email", errors, "Email", required=False, max_len=100, pattern=EMAIL_RE),
            "role": form_choice("role", ROLES, errors, "Role"),
        }
        if row["role"] == "admin" and data["role"] == "user" and user_repo.count_admin() <= 1:
            errors.append("Minimal harus ada satu admin.")
        pw = request.form.get("password") or ""
        if pw:
            errors += validate_new_password(pw, request.form.get("konfirmasi") or "", row["username"])
        if not errors:
            user_repo.update(id_user, data["nama_lengkap"], data["email"], data["role"])
            if pw:
                user_repo.set_password(id_user, pw, wajib_ganti=True)
            flash("Data pengguna berhasil diperbarui.", "success")
            return redirect(url_for("users.index"))
        for e in errors:
            flash(e, "danger")
    return render_template("users/form.html", data=data, mode="edit")


@bp.route("/<int:id_user>/hapus", methods=["POST"])
@admin_required
def hapus(id_user):
    row = user_repo.get(id_user) or abort(404)
    if id_user == session.get("user_id"):
        flash("Anda tidak dapat menghapus akun sendiri.", "danger")
    elif row["role"] == "admin" and user_repo.count_admin() <= 1:
        flash("Minimal harus ada satu admin.", "danger")
    else:
        user_repo.delete(id_user)
        current_app.logger.info("User %s dihapus oleh %s", row["username"], session.get("username"))
        flash(f"Pengguna {row['username']} berhasil dihapus.", "success")
    return redirect(url_for("users.index"))
