"""Import data kerusakan dari file .xlsx / .csv dengan pratinjau dan validasi."""
import io
import json
import os
import re
import time
import uuid

from flask import (Blueprint, current_app, flash, redirect, render_template, request, send_file, session,
                   url_for)

from ml.constants import REQUIRED_IMPORT_COLUMNS
from ml.preprocessing import list_sheets, missing_columns, read_dataset, validate_records
from models import file_repo, kerusakan_repo

from .utils import admin_required, current_user_id, validate_import_file

bp = Blueprint("import_data", __name__, url_prefix="/import")
TOKEN_RE = re.compile(r"^[0-9a-f]{32}$")


def _folder():
    folder = current_app.config["IMPORT_FOLDER"]
    os.makedirs(folder, exist_ok=True)
    return folder


def _result_name(token: str) -> str:
    return f"import_{token}.json"


def _cleanup_old(max_age=86400):
    # pratinjau import disimpan di database (tabel_file) agar tetap ada walau request berikutnya
    # ditangani server lain (Vercel/serverless); file upload mentah hanya dipakai dalam satu request.
    file_repo.delete_older_than("import", max_age // 3600)
    now = time.time()
    for name in os.listdir(_folder()):
        path = os.path.join(_folder(), name)
        try:
            if os.path.isfile(path) and now - os.path.getmtime(path) > max_age and not name.startswith("."):
                os.remove(path)
        except OSError:
            pass


def _token_files(token: str):
    folder = _folder()
    return [os.path.join(folder, n) for n in os.listdir(folder) if n.startswith(token)]


def _load_result(token: str | None):
    if not token or not TOKEN_RE.match(token):
        return None
    f = file_repo.get(_result_name(token))
    return json.loads(f["isi"]) if f else None


def _discard(token: str | None):
    if token and TOKEN_RE.match(token):
        file_repo.delete(_result_name(token))
        for p in _token_files(token):
            try:
                os.remove(p)
            except OSError:
                pass
    session.pop("import_token", None)


@bp.route("/")
@admin_required
def index():
    return render_template("import/upload.html", kolom=REQUIRED_IMPORT_COLUMNS)


@bp.route("/unggah", methods=["POST"])
@admin_required
def unggah():
    _cleanup_old()
    _discard(session.get("import_token"))
    errors = []
    storage = request.files.get("file")
    if not storage or not storage.filename:
        flash("Pilih file .xlsx atau .csv terlebih dahulu.", "danger")
        return redirect(url_for("import_data.index"))
    ext = validate_import_file(storage, errors)
    header_raw = (request.form.get("header_row") or "").strip()
    header_row = None
    if header_raw:
        if not header_raw.isdigit() or not (1 <= int(header_raw) <= 100):
            errors.append("Nomor baris header harus angka 1-100.")
        else:
            header_row = int(header_raw)
    sheet = (request.form.get("sheet") or "").strip()[:50] or None
    if errors:
        for e in errors:
            flash(e, "danger")
        return redirect(url_for("import_data.index"))

    token = uuid.uuid4().hex
    path = os.path.join(_folder(), f"{token}.{ext}")
    storage.save(path)
    try:
        sheets = list_sheets(path) if ext == "xlsx" else []
        if sheet and sheets and sheet not in sheets:
            raise ValueError(f"Sheet '{sheet}' tidak ada. Sheet tersedia: {', '.join(sheets)}")
        df, header_used = read_dataset(path, f"x.{ext}", header_row=header_row, sheet_name=sheet)
        if len(df) > current_app.config["IMPORT_MAX_ROWS"]:
            raise ValueError(f"Jumlah baris melebihi batas {current_app.config['IMPORT_MAX_ROWS']}.")
        lacking = missing_columns(df)
        if lacking:
            raise ValueError("Kolom wajib tidak ditemukan: " + ", ".join(lacking) +
                             f". Kolom terbaca: {', '.join(c for c in df.columns if c != '_baris')}")
        valid, invalid = validate_records(df, kerusakan_repo.existing_keys())
    except Exception as e:  # noqa: BLE001 - tampilkan pesan yang jelas ke pengguna
        current_app.logger.warning("Import gagal dibaca: %s", e)
        _discard(token)
        flash(f"File tidak dapat diproses: {e}", "danger")
        return redirect(url_for("import_data.index"))

    result = {
        "nama_file": os.path.basename(storage.filename)[:100], "header": header_used,
        "sheet": sheet or (sheets[0] if sheets else None), "sheets": sheets,
        "total": len(df), "valid": valid, "invalid": invalid,
        "berlabel": sum(1 for v in valid if v["prioritas"]),
    }
    os.remove(path)
    file_repo.put(_result_name(token), "import", "application/json", json.dumps(result).encode("utf-8"))
    session["import_token"] = token
    return redirect(url_for("import_data.pratinjau"))


@bp.route("/pratinjau")
@admin_required
def pratinjau():
    token = session.get("import_token")
    result = _load_result(token)
    if not result:
        flash("Tidak ada data import yang menunggu konfirmasi.", "warning")
        return redirect(url_for("import_data.index"))
    return render_template("import/preview.html", r=result, token=token)


@bp.route("/simpan", methods=["POST"])
@admin_required
def simpan():
    token = session.get("import_token")
    if not token or request.form.get("token") != token:
        flash("Sesi import tidak valid atau sudah kedaluwarsa. Unggah ulang file.", "danger")
        return redirect(url_for("import_data.index"))
    result = _load_result(token)
    if not result or not result["valid"]:
        _discard(token)
        flash("Tidak ada baris valid untuk disimpan.", "warning")
        return redirect(url_for("import_data.index"))
    # validasi ulang duplikat terhadap database (bisa berubah sejak pratinjau)
    keys = kerusakan_repo.existing_keys()
    rows = [v for v in result["valid"]
            if (v["kode_ruas"], v["tanggal_survei"], v["jenis_kerusakan"]) not in keys]
    skipped = len(result["valid"]) - len(rows)
    try:
        info = kerusakan_repo.import_rows(rows, current_user_id())
    except Exception:
        current_app.logger.exception("Import gagal disimpan")
        flash("Terjadi kesalahan saat menyimpan data. Tidak ada data yang disimpan.", "danger")
        return redirect(url_for("import_data.pratinjau"))
    _discard(token)
    current_app.logger.info("Import %s: %s", result["nama_file"], info)
    msg = f"Import berhasil: {info['kerusakan_baru']} data kerusakan dan {info['ruas_baru']} ruas baru disimpan."
    if skipped:
        msg += f" {skipped} baris dilewati karena sudah ada di database."
    flash(msg, "success")
    return redirect(url_for("kerusakan.index"))


@bp.route("/batal", methods=["POST"])
@admin_required
def batal():
    _discard(session.get("import_token"))
    flash("Import dibatalkan.", "info")
    return redirect(url_for("import_data.index"))


@bp.route("/template.csv")
@admin_required
def template():
    header = REQUIRED_IMPORT_COLUMNS + ["prioritas"]
    contoh = ["RJ-PDG-101", "Jl. Contoh (Segmen 1)", "Padang Barat", "2026-01-15", "Aspal", "Lokal",
              "Lubang", "Sedang", "Belum Pernah", "25.5", "120", "3500", ""]
    # urutan contoh mengikuti header
    order = dict(zip(["kode_ruas", "nama_ruas", "kecamatan", "tanggal_survei", "jenis_permukaan",
                      "fungsi_jalan", "jenis_kerusakan", "tingkat_kerusakan", "riwayat_penanganan",
                      "persentase_kerusakan", "panjang_kerusakan", "volume_lalu_lintas", "prioritas"], contoh))
    content = ",".join(header) + "\n" + ",".join(order[h] for h in header) + "\n"
    return send_file(io.BytesIO(content.encode("utf-8-sig")), mimetype="text/csv",
                     as_attachment=True, download_name="template_import_siprija.csv")
