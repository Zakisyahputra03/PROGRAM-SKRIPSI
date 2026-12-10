"""SIPRIJA - Sistem Prediksi Prioritas Penanganan Jalan.

Jalankan:  python app.py   (atau: flask --app app run)
"""
import logging
import os
import sys
import time
from datetime import date, datetime
from decimal import Decimal
from logging.handlers import RotatingFileHandler

from flask import Flask, flash, redirect, render_template, request, session, url_for
from flask_wtf.csrf import CSRFError, CSRFProtect
from sqlalchemy.exc import OperationalError
from werkzeug.middleware.proxy_fix import ProxyFix

from config import PASSWORD_PLACEHOLDER, Config
from ml import constants as C
from models import db

csrf = CSRFProtect()


def _setup_logging(app):
    os.makedirs(app.config["LOG_FOLDER"], exist_ok=True)
    handler = RotatingFileHandler(os.path.join(app.config["LOG_FOLDER"], "app.log"),
                                  maxBytes=1_000_000, backupCount=5, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s"))
    handler.setLevel(logging.INFO)
    app.logger.addHandler(handler)
    app.logger.setLevel(logging.INFO)
    if os.getenv("LOG_TO_STDOUT", "0") == "1":
        # di hosting (Render) file log tidak permanen; log dibaca dari dashboard hosting
        console = logging.StreamHandler(sys.stdout)
        console.setFormatter(handler.formatter)
        console.setLevel(logging.INFO)
        app.logger.addHandler(console)


def _register_session_guard(app):
    timeout = app.config["PERMANENT_SESSION_LIFETIME"].total_seconds()
    open_endpoints = {"auth.login", "auth.logout", "static", "dashboard.root"}

    @app.before_request
    def guard():
        if request.endpoint in open_endpoints or not session.get("user_id"):
            return None
        now = time.time()
        if now - session.get("last_activity", 0) > timeout:
            session.clear()
            if request.is_json:
                return {"ok": False, "error": "Sesi berakhir karena tidak aktif 30 menit. Silakan login ulang."}, 401
            flash("Sesi Anda berakhir karena tidak aktif selama 30 menit. Silakan login kembali.", "warning")
            return redirect(url_for("auth.login"))
        session["last_activity"] = now
        if session.get("wajib_ganti") and request.endpoint not in ("auth.ganti_password",):
            flash("Anda wajib mengganti password awal sebelum menggunakan aplikasi.", "warning")
            return redirect(url_for("auth.ganti_password"))
        return None

    @app.after_request
    def security_headers(resp):
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        resp.headers.setdefault("Referrer-Policy", "same-origin")
        if session.get("user_id"):
            resp.headers.setdefault("Cache-Control", "no-store")
        return resp


def _register_errors(app):
    def render(code, title, message):
        return render_template("errors/error.html", code=code, title=title, message=message), code

    @app.errorhandler(400)
    def bad_request(e):
        return render(400, "Permintaan tidak valid", "Data yang dikirim tidak valid.")

    @app.errorhandler(403)
    def forbidden(e):
        return render(403, "Akses ditolak", "Halaman ini hanya dapat diakses oleh admin.")

    @app.errorhandler(404)
    def not_found(e):
        return render(404, "Tidak ditemukan", "Halaman atau data yang Anda cari tidak ditemukan.")

    @app.errorhandler(413)
    def too_large(e):
        return render(413, "File terlalu besar", "Ukuran file melebihi batas yang diizinkan.")

    @app.errorhandler(CSRFError)
    def csrf_error(e):
        app.logger.warning("CSRF gagal: %s %s", request.path, e.description)
        if request.is_json:
            return {"ok": False, "error": "Token keamanan tidak valid. Muat ulang halaman."}, 400
        return render(400, "Token keamanan tidak valid",
                      "Formulir kedaluwarsa atau tidak sah. Muat ulang halaman lalu coba lagi.")

    @app.errorhandler(OperationalError)
    def db_error(e):
        app.logger.error("Kesalahan database: %s", e)
        return render(503, "Database tidak tersedia",
                      "Tidak dapat terhubung ke database MySQL. Pastikan server MySQL berjalan dan konfigurasi .env benar.")

    @app.errorhandler(500)
    def server_error(e):
        app.logger.exception("Kesalahan server: %s", e)
        return render(500, "Kesalahan sistem", "Terjadi kesalahan pada server. Silakan coba lagi atau hubungi admin.")


def _hosting_config_problems() -> list[str]:
    """Pengaturan wajib di hosting serverless (Vercel) yang belum diisi."""
    if not os.getenv("VERCEL"):
        return []
    problems = []
    if not os.getenv("SECRET_KEY"):
        problems.append("SECRET_KEY")
    if not os.getenv("DATABASE_URL") and not os.getenv("DB_HOST"):
        problems.append("DATABASE_URL")
    if PASSWORD_PLACEHOLDER.search(os.getenv("DATABASE_URL", "")) and not os.getenv("DB_PASSWORD"):
        problems.append("DB_PASSWORD")
    return problems


def _register_hosting_check(app):
    """Di Vercel, tanpa SECRET_KEY setiap server memakai kunci acak berbeda sehingga login selalu
    gagal ("Token keamanan tidak valid"). Tampilkan penyebabnya dengan jelas daripada error membingungkan."""
    problems = _hosting_config_problems()
    if not problems:
        return
    app.logger.error("Environment variable belum diisi di Vercel: %s", ", ".join(problems))

    @app.before_request
    def config_missing():
        if request.endpoint == "static":
            return None
        return render_template(
            "errors/error.html", code=500, title="Pengaturan hosting belum lengkap",
            message=("Environment variable berikut belum diisi di Vercel: " + ", ".join(problems) +
                     ". Isi di Vercel > Settings > Environment Variables, lalu Redeploy "
                     "(lihat docs/DEPLOY_VERCEL.md).")), 500


def _register_template_helpers(app):
    @app.context_processor
    def inject():
        return {"C": C, "cfg": app.config, "now": datetime.now(),
                "current_user": {"id": session.get("user_id"), "nama": session.get("nama"),
                                 "username": session.get("username"), "role": session.get("role")}}

    @app.template_filter("angka")
    def angka(v, digits=0):
        if v is None or v == "":
            return "-"
        v = float(v) if isinstance(v, Decimal) else v
        s = f"{v:,.{digits}f}"
        return s.replace(",", "X").replace(".", ",").replace("X", ".")

    @app.template_filter("persen")
    def persen(v, digits=2):
        return "-" if v is None else f"{float(v) * 100:.{digits}f}%".replace(".", ",")

    @app.template_filter("sci")
    def sci(v):
        v = float(v)
        if v == 0:
            return "0"
        return f"{v:.4f}" if 1e-3 <= abs(v) < 1e5 else f"{v:.4e}"

    @app.template_filter("log")
    def log(v):
        import math
        return math.log(float(v)) if v and float(v) > 0 else float("-inf")

    @app.template_filter("tgl")
    def tgl(v, with_time=False):
        if not v:
            return "-"
        if isinstance(v, str):
            try:
                v = datetime.fromisoformat(v)
            except ValueError:
                return v
        if isinstance(v, datetime) and with_time:
            return v.strftime("%d-%m-%Y %H:%M")
        return v.strftime("%d-%m-%Y") if isinstance(v, (date, datetime)) else str(v)


def create_app(overrides: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)
    app.config["DATABASE_URL"] = Config.database_url()
    if overrides:
        app.config.update(overrides)
    for key in ("FOTO_FOLDER", "IMPORT_FOLDER", "MODEL_FOLDER"):
        os.makedirs(app.config[key], exist_ok=True)

    _setup_logging(app)
    if not os.getenv("SECRET_KEY") and not app.config.get("TESTING"):
        app.logger.warning("SECRET_KEY belum diatur di .env - sesi akan hilang setiap server restart.")
    _register_hosting_check(app)
    csrf.init_app(app)
    db.init_engine(app.config["DATABASE_URL"], Config.db_connect_args())
    if os.getenv("BEHIND_PROXY", "0") == "1":
        # di hosting (Render) aplikasi berada di belakang proxy HTTPS
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

    from routes import register_blueprints
    register_blueprints(app)
    _register_session_guard(app)
    _register_errors(app)
    _register_template_helpers(app)
    return app


if __name__ == "__main__":
    application = create_app()
    application.run(host="127.0.0.1", port=int(os.getenv("PORT", "5000")),
                    debug=os.getenv("FLASK_DEBUG", "0") == "1")
