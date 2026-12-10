"""Helper bersama: dekorator akses, pagination, validasi form & file."""
import math
import os
import re
import uuid
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from functools import wraps
from urllib.parse import urlencode

from flask import abort, current_app, flash, redirect, request, session, url_for


# ---------------------------------------------------------------------------
# Akses
# ---------------------------------------------------------------------------
def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            if request.accept_mimetypes.best == "application/json" or request.is_json:
                return {"ok": False, "error": "Sesi berakhir, silakan login kembali."}, 401
            flash("Silakan login terlebih dahulu.", "warning")
            return redirect(url_for("auth.login", next=request.full_path if request.method == "GET" else None))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if session.get("role") != "admin":
            abort(403)
        return view(*args, **kwargs)
    return wrapped


def current_user_id():
    return session.get("user_id")


def is_admin() -> bool:
    return session.get("role") == "admin"


def safe_next(target: str | None) -> str | None:
    """Cegah open redirect: hanya path lokal."""
    if target and target.startswith("/") and not target.startswith("//") and "\\" not in target:
        return target
    return None


# ---------------------------------------------------------------------------
# Pagination
# ---------------------------------------------------------------------------
class Pagination:
    def __init__(self, page: int, per_page: int, total: int, args: dict):
        self.page, self.per_page, self.total = page, per_page, total
        self.pages = max(1, math.ceil(total / per_page)) if per_page else 1
        self.args = {k: v for k, v in args.items() if k != "page" and v not in (None, "")}

    @property
    def start(self):
        return 0 if self.total == 0 else (self.page - 1) * self.per_page + 1

    @property
    def end(self):
        return min(self.page * self.per_page, self.total)

    def url(self, page: int) -> str:
        return request.path + "?" + urlencode({**self.args, "page": page})

    def window(self, size: int = 2):
        lo, hi = max(1, self.page - size), min(self.pages, self.page + size)
        return range(lo, hi + 1)


def get_page() -> int:
    try:
        return max(1, int(request.args.get("page", 1)))
    except ValueError:
        return 1


def filters_from_args(keys) -> dict:
    return {k: request.args.get(k, "").strip()[:100] for k in keys}


# ---------------------------------------------------------------------------
# Validasi nilai form
# ---------------------------------------------------------------------------
def form_str(name: str, errors: list, label: str, required=True, max_len=255, pattern=None, pattern_msg=None):
    val = (request.form.get(name) or "").strip()
    if not val:
        if required:
            errors.append(f"{label} wajib diisi.")
        return None
    if len(val) > max_len:
        errors.append(f"{label} maksimal {max_len} karakter.")
    if pattern and not re.fullmatch(pattern, val):
        errors.append(pattern_msg or f"{label} tidak valid.")
    return val


def form_choice(name: str, options, errors: list, label: str, required=True):
    val = (request.form.get(name) or "").strip()
    if not val:
        if required:
            errors.append(f"{label} wajib dipilih.")
        return None
    if val not in options:
        errors.append(f"{label} tidak valid.")
        return None
    return val


def form_number(name: str, errors: list, label: str, lo=None, hi=None, required=True, integer=False):
    raw = (request.form.get(name) or "").strip().replace(",", ".")
    if not raw:
        if required:
            errors.append(f"{label} wajib diisi.")
        return None
    try:
        num = Decimal(raw)
        if not num.is_finite():
            raise InvalidOperation
    except InvalidOperation:
        errors.append(f"{label} harus berupa angka.")
        return None
    if integer and num != num.to_integral_value():
        errors.append(f"{label} harus bilangan bulat.")
        return None
    if (lo is not None and num < Decimal(str(lo))) or (hi is not None and num > Decimal(str(hi))):
        errors.append(f"{label} harus di antara {lo} dan {hi}.")
        return None
    return int(num) if integer else float(num)


def form_date(name: str, errors: list, label: str, required=True):
    raw = (request.form.get(name) or "").strip()
    if not raw:
        if required:
            errors.append(f"{label} wajib diisi.")
        return None
    try:
        d = datetime.strptime(raw, "%Y-%m-%d").date()
    except ValueError:
        errors.append(f"{label} tidak valid (format YYYY-MM-DD).")
        return None
    if d > date.today() or d.year < 2000:
        errors.append(f"{label} tidak boleh di masa depan atau sebelum tahun 2000.")
        return None
    return d


# ---------------------------------------------------------------------------
# Validasi file upload
# ---------------------------------------------------------------------------
IMAGE_SIGNATURES = {
    "jpg": [b"\xff\xd8\xff"],
    "jpeg": [b"\xff\xd8\xff"],
    "png": [b"\x89PNG\r\n\x1a\n"],
}


def file_size(storage) -> int:
    storage.stream.seek(0, os.SEEK_END)
    size = storage.stream.tell()
    storage.stream.seek(0)
    return size


def file_ext(filename: str) -> str:
    return filename.rsplit(".", 1)[-1].lower() if "." in filename else ""


def validate_image(storage, errors: list):
    """Kembalikan ekstensi jika file foto valid (jpg/png, <= FOTO_MAX_BYTES, signature cocok)."""
    ext = file_ext(storage.filename or "")
    if ext not in IMAGE_SIGNATURES:
        errors.append("Foto harus berformat JPG atau PNG.")
        return None
    size = file_size(storage)
    if size == 0:
        errors.append("File foto kosong.")
        return None
    if size > current_app.config["FOTO_MAX_BYTES"]:
        errors.append("Ukuran foto maksimal 2 MB.")
        return None
    head = storage.stream.read(16)
    storage.stream.seek(0)
    if not any(head.startswith(sig) for sig in IMAGE_SIGNATURES[ext]):
        errors.append("Isi file bukan gambar JPG/PNG yang valid.")
        return None
    return "jpg" if ext == "jpeg" else ext


IMAGE_MIME = {"jpg": "image/jpeg", "png": "image/png"}


def save_image(storage, ext: str) -> str:
    """Simpan foto ke tabel_file (database) dan return nama filenya."""
    from models import file_repo
    name = f"{uuid.uuid4().hex}.{ext}"
    storage.stream.seek(0)
    file_repo.put(name, "foto", IMAGE_MIME.get(ext, "application/octet-stream"), storage.stream.read())
    return name


def remove_image(name: str | None):
    if not name:
        return
    from models import file_repo
    name = os.path.basename(name)
    file_repo.delete(name)
    # foto lama (sebelum pindah ke database) masih berupa file di uploads/foto
    path = os.path.join(current_app.config["FOTO_FOLDER"], name)
    try:
        if os.path.exists(path):
            os.remove(path)
    except OSError:
        current_app.logger.warning("Gagal menghapus foto %s", name)


def validate_import_file(storage, errors: list):
    """File import: .xlsx (zip) atau .csv (teks), maks IMPORT_MAX_BYTES."""
    ext = file_ext(storage.filename or "")
    if ext not in ("xlsx", "csv"):
        errors.append("File harus berformat .xlsx atau .csv.")
        return None
    size = file_size(storage)
    if size == 0:
        errors.append("File kosong.")
        return None
    if size > current_app.config["IMPORT_MAX_BYTES"]:
        errors.append("Ukuran file maksimal 5 MB.")
        return None
    head = storage.stream.read(2048)
    storage.stream.seek(0)
    if ext == "xlsx" and not head.startswith(b"PK\x03\x04"):
        errors.append("Isi file bukan dokumen Excel .xlsx yang valid.")
        return None
    if ext == "csv" and b"\x00" in head:
        errors.append("Isi file bukan teks CSV yang valid.")
        return None
    return ext
