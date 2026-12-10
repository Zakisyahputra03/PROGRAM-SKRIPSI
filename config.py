"""Konfigurasi aplikasi. Nilai dibaca dari file .env (lihat .env.example)."""
import os
import secrets
from datetime import timedelta
from urllib.parse import quote_plus

from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_hex(32)

    DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
    DB_PORT = int(os.getenv("DB_PORT", "3306"))
    DB_USER = os.getenv("DB_USER", "root")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")
    DB_NAME = os.getenv("DB_NAME", "siprija")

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

    UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
    FOTO_FOLDER = os.path.join(BASE_DIR, "uploads", "foto")
    IMPORT_FOLDER = os.path.join(BASE_DIR, "uploads", "import")
    MODEL_FOLDER = os.path.join(BASE_DIR, "ml", "saved_models")
    LOG_FOLDER = os.path.join(BASE_DIR, "logs")

    PER_PAGE = 10
    INSTANSI = "Dinas Pekerjaan Umum dan Penataan Ruang Kota Padang"
    APP_NAME = "SIPRIJA"
    APP_TITLE = "Sistem Prediksi Prioritas Penanganan Jalan"

    @classmethod
    def database_url(cls, with_db: bool = True) -> str:
        url = (f"mysql+pymysql://{quote_plus(cls.DB_USER)}:{quote_plus(cls.DB_PASSWORD)}"
               f"@{cls.DB_HOST}:{cls.DB_PORT}")
        return f"{url}/{cls.DB_NAME}?charset=utf8mb4" if with_db else f"{url}/?charset=utf8mb4"
