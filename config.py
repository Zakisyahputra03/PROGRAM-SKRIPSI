"""Konfigurasi aplikasi. Nilai dibaca dari file .env (lihat .env.example)."""
import os
import re
import secrets
import tempfile
from datetime import timedelta
from urllib.parse import quote_plus

from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# Penanda password di connection string Supabase, mis. [YOUR-PASSWORD] / [YOUR-DATABASE-PASSWORD]
PASSWORD_PLACEHOLDER = re.compile(r"\[YOUR-[A-Z-]*PASSWORD\]")
# ENV_FILE memungkinkan memakai file konfigurasi lain, mis. .env.supabase untuk database online
load_dotenv(os.path.join(BASE_DIR, os.getenv("ENV_FILE", ".env")))

# Vercel mengisi VERCEL=1 otomatis. Di sana disk hanya-baca kecuali /tmp, dan aplikasi
# berjalan di belakang proxy HTTPS, sehingga beberapa nilai bawaan disesuaikan.
ON_VERCEL = bool(os.getenv("VERCEL"))
WRITABLE_DIR = os.path.join(tempfile.gettempdir(), "siprija") if ON_VERCEL else BASE_DIR
for _key, _value in (("LOG_TO_STDOUT", "1"), ("BEHIND_PROXY", "1"), ("SESSION_COOKIE_SECURE", "1")):
    if ON_VERCEL:
        os.environ.setdefault(_key, _value)


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_hex(32)

    DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
    DB_PORT = int(os.getenv("DB_PORT", "3306"))
    DB_USER = os.getenv("DB_USER", "root")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")
    DB_NAME = os.getenv("DB_NAME", "siprija")
    # SSL ke MySQL (wajib untuk database online seperti Aiven):
    #   DB_SSL_CA = isi sertifikat CA (teks -----BEGIN CERTIFICATE-----...) atau path file .pem
    #   DB_SSL=1  = koneksi terenkripsi tanpa verifikasi sertifikat (jika DB_SSL_CA tidak diisi)
    DB_SSL_CA = os.getenv("DB_SSL_CA", "").strip()
    DB_SSL = os.getenv("DB_SSL", "0") == "1"
    # PostgreSQL (mis. Supabase): isi DATABASE_URL = postgresql://user:password@host:port/dbname
    # Jika diisi, DB_HOST/DB_PORT/DB_USER/DB_NAME diabaikan. Teks [YOUR-PASSWORD] atau
    # [YOUR-DATABASE-PASSWORD] di URL (format bawaan Supabase) otomatis diganti dengan DB_PASSWORD.
    DATABASE_URL = os.getenv("DATABASE_URL", "").strip()

    # Sesi: timeout 30 menit tanpa aktivitas
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=int(os.getenv("SESSION_TIMEOUT_MINUTES", "30")))
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.getenv("SESSION_COOKIE_SECURE", "0") == "1"

    WTF_CSRF_TIME_LIMIT = None          # token berlaku selama sesi

    MAX_CONTENT_LENGTH = 10 * 1024 * 1024    # batas total request 10 MB
    IMPORT_MAX_BYTES = 5 * 1024 * 1024       # file import maks 5 MB
    FOTO_MAX_BYTES = 2 * 1024 * 1024         # foto maks 2 MB
    IMPORT_MAX_ROWS = 5000

    UPLOAD_FOLDER = os.path.join(WRITABLE_DIR, "uploads")
    FOTO_FOLDER = os.path.join(WRITABLE_DIR, "uploads", "foto")
    IMPORT_FOLDER = os.path.join(WRITABLE_DIR, "uploads", "import")
    MODEL_FOLDER = os.path.join(WRITABLE_DIR, "ml", "saved_models")
    LOG_FOLDER = os.path.join(WRITABLE_DIR, "logs")

    PER_PAGE = 10
    INSTANSI = "Dinas Pekerjaan Umum dan Penataan Ruang Kota Padang"
    APP_NAME = "SIPRIJA"
    APP_TITLE = "Sistem Prediksi Prioritas Penanganan Jalan"

    @classmethod
    def is_postgres(cls) -> bool:
        return cls.DATABASE_URL.startswith(("postgres://", "postgresql://", "postgresql+"))

    @classmethod
    def _postgres_url(cls) -> str:
        url = PASSWORD_PLACEHOLDER.sub(lambda _: quote_plus(cls.DB_PASSWORD), cls.DATABASE_URL)
        scheme, rest = url.split("://", 1)
        if "+" not in scheme:
            scheme = "postgresql+psycopg2"
        url = f"{scheme}://{rest}"
        host = rest.rsplit("@", 1)[-1]
        if "sslmode=" not in url and not host.startswith(("localhost", "127.0.0.1")):
            url += ("&" if "?" in url else "?") + "sslmode=require"
        return url

    @classmethod
    def database_url(cls, with_db: bool = True) -> str:
        if cls.is_postgres():
            return cls._postgres_url()
        url = (f"mysql+pymysql://{quote_plus(cls.DB_USER)}:{quote_plus(cls.DB_PASSWORD)}"
               f"@{cls.DB_HOST}:{cls.DB_PORT}")
        return f"{url}/{cls.DB_NAME}?charset=utf8mb4" if with_db else f"{url}/?charset=utf8mb4"

    @classmethod
    def db_connect_args(cls) -> dict:
        """Argumen koneksi PyMySQL (SSL) untuk create_engine(..., connect_args=...)."""
        if cls.is_postgres():
            return {}  # SSL PostgreSQL diatur lewat sslmode di URL
        ca = cls.DB_SSL_CA
        if ca:
            if "BEGIN CERTIFICATE" in ca:  # isi sertifikat ditempel langsung di environment variable
                path = os.path.join(tempfile.gettempdir(), "siprija-db-ca.pem")
                with open(path, "w", encoding="utf-8") as f:
                    f.write(ca.replace("\\n", "\n") + "\n")
                ca = path
            return {"ssl": {"ca": ca}}
        if cls.DB_SSL:
            return {"ssl": {"check_hostname": False, "verify_mode": "none"}}
        return {}
