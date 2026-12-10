"""Login, logout, ganti password."""
import re
import threading
import time

from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for

from models import user_repo

from .utils import login_required, safe_next

bp = Blueprint("auth", __name__)

# Pembatasan percobaan login: 5 kali gagal -> kunci 5 menit (per username + IP)
MAX_ATTEMPTS, LOCK_SECONDS = 5, 300
_attempts: dict[str, list] = {}
_lock = threading.Lock()


def _key(username: str) -> str:
    return f"{username.lower()}|{request.remote_addr}"


def _is_locked(key: str) -> int:
    with _lock:
        count, until = _attempts.get(key, [0, 0])
        return int(until - time.time()) if until > time.time() else 0


def _register_fail(key: str):
    with _lock:
        count, until = _attempts.get(key, [0, 0])
        count += 1
        _attempts[key] = [0, time.time() + LOCK_SECONDS] if count >= MAX_ATTEMPTS else [count, 0]


def validate_new_password(pw: str, confirm: str, username: str | None = None) -> list[str]:
    errors = []
    if len(pw) < 8:
        errors.append("Password minimal 8 karakter.")
    if not re.search(r"[A-Za-z]", pw) or not re.search(r"\d", pw):
        errors.append("Password harus mengandung huruf dan angka.")
    if username and pw.lower() == username.lower():
        errors.append("Password tidak boleh sama dengan username.")
    if pw in ("admin123", "petugas123", "password1", "12345678a"):
        errors.append("Password terlalu umum, gunakan password lain.")
    if pw != confirm:
        errors.append("Konfirmasi password tidak sama.")
    return errors


@bp.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("dashboard.index"))
    username = ""
    if request.method == "POST":
        username = (request.form.get("username") or "").strip()[:50]
        password = request.form.get("password") or ""
        key = _key(username)
        wait = _is_locked(key)
        if not username or not password:
            flash("Username dan password wajib diisi.", "danger")
        elif wait:
            flash(f"Terlalu banyak percobaan gagal. Coba lagi dalam {wait // 60 + 1} menit.", "danger")
        else:
            user = user_repo.get_by_username(username)
            if user and user_repo.check_password(password, user["password_hash"]):
                _attempts.pop(key, None)
                session.clear()
                session.permanent = True
                session.update(user_id=user["id_user"], username=user["username"],
                               nama=user["nama_lengkap"], role=user["role"],
                               wajib_ganti=bool(user["wajib_ganti_password"]), last_activity=time.time())
                user_repo.touch_login(user["id_user"])
                current_app.logger.info("Login berhasil: %s", username)
                if session["wajib_ganti"]:
                    flash("Demi keamanan, silakan ganti password awal Anda.", "warning")
                    return redirect(url_for("auth.ganti_password"))
                return redirect(safe_next(request.args.get("next")) or url_for("dashboard.index"))
            _register_fail(key)
            current_app.logger.warning("Login gagal: %s dari %s", username, request.remote_addr)
            flash("Username atau password salah.", "danger")
    return render_template("auth/login.html", username=username)


@bp.route("/logout", methods=["POST"])
def logout():
    user = session.get("username")
    session.clear()
    if user:
        current_app.logger.info("Logout: %s", user)
    flash("Anda telah keluar dari sistem.", "info")
    return redirect(url_for("auth.login"))


@bp.route("/ganti-password", methods=["GET", "POST"])
@login_required
def ganti_password():
    if request.method == "POST":
        lama = request.form.get("password_lama") or ""
        baru = request.form.get("password_baru") or ""
        konf = request.form.get("konfirmasi") or ""
        user = user_repo.get_with_hash(session["user_id"])
        errors = []
        if not user or not user_repo.check_password(lama, user["password_hash"]):
            errors.append("Password lama salah.")
        errors += validate_new_password(baru, konf, session.get("username"))
        if lama and baru and lama == baru:
            errors.append("Password baru harus berbeda dari password lama.")
        if errors:
            for e in errors:
                flash(e, "danger")
        else:
            user_repo.set_password(session["user_id"], baru, wajib_ganti=False)
            session["wajib_ganti"] = False
            current_app.logger.info("Password diganti: %s", session.get("username"))
            flash("Password berhasil diganti.", "success")
            return redirect(url_for("dashboard.index"))
    return render_template("auth/ganti_password.html")
