"""Pembacaan file dataset, validasi data, dan preprocessing fitur.

Modul ini tidak bergantung pada database sehingga dapat diuji dengan pytest.
"""
from __future__ import annotations

import csv
import re
from datetime import date, datetime, timedelta

import numpy as np
import pandas as pd
from sklearn.preprocessing import OneHotEncoder

from .constants import (
    CATEGORICAL_FEATURES, FEATURES, KECAMATAN, LABEL,
    NUMERIC_FEATURES, PRIORITAS, REQUIRED_IMPORT_COLUMNS,
)

KNOWN_COLUMNS = set(REQUIRED_IMPORT_COLUMNS) | {LABEL}

# Nama kolom alternatif yang sering muncul pada file Excel
COLUMN_ALIASES = {
    "persentase": "persentase_kerusakan",
    "persentase_kerusakan_persen": "persentase_kerusakan",
    "panjang_kerusakan_m": "panjang_kerusakan",
    "volume_lalu_lintas_kend_hari": "volume_lalu_lintas",
    "lhr": "volume_lalu_lintas",
    "tanggal": "tanggal_survei",
    "tgl_survei": "tanggal_survei",
    "label": "prioritas",
    "prioritas_penanganan": "prioritas",
}


# ---------------------------------------------------------------------------
# Normalisasi nama kolom & nilai
# ---------------------------------------------------------------------------
def normalize_column_name(name) -> str:
    """'Persentase Kerusakan (%)' -> 'persentase_kerusakan'."""
    if name is None or (isinstance(name, float) and np.isnan(name)):
        return ""
    s = str(name).strip().lower()
    s = re.sub(r"\(.*?\)", "", s)          # hapus satuan dalam kurung
    s = re.sub(r"[^a-z0-9]+", "_", s).strip("_")
    return COLUMN_ALIASES.get(s, s)


def _is_blank(v) -> bool:
    if v is None:
        return True
    if isinstance(v, float) and np.isnan(v):
        return True
    if v is pd.NaT:
        return True
    return isinstance(v, str) and v.strip() == ""


def canonical_category(value, options):
    """Cocokkan nilai kategori tanpa memperhatikan huruf besar/kecil & spasi."""
    if _is_blank(value):
        return None
    key = re.sub(r"\s+", " ", str(value)).strip().lower()
    for opt in options:
        if opt.lower() == key:
            return opt
    return None


def parse_number(value) -> float:
    if _is_blank(value):
        raise ValueError("kosong")
    if isinstance(value, (int, float, np.integer, np.floating)) and not isinstance(value, bool):
        return float(value)
    s = str(value).strip().replace(" ", "")
    if re.fullmatch(r"-?\d{1,3}(\.\d{3})+(,\d+)?", s):   # format 1.234,5
        s = s.replace(".", "").replace(",", ".")
    else:
        s = s.replace(",", ".")
    return float(s)


def parse_date(value) -> date:
    if _is_blank(value):
        raise ValueError("kosong")
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, pd.Timestamp):
        return value.date()
    if isinstance(value, (int, float, np.integer, np.floating)):
        # nomor seri tanggal Excel
        return (datetime(1899, 12, 30) + timedelta(days=float(value))).date()
    s = str(value).strip()
    for fmt in ("%Y-%m-%d", "%Y-%m-%d %H:%M:%S", "%d/%m/%Y", "%d-%m-%Y", "%d/%m/%y", "%m/%d/%Y"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    raise ValueError("format tanggal tidak dikenali")


# ---------------------------------------------------------------------------
# Pembacaan file Excel / CSV dengan deteksi baris header
# ---------------------------------------------------------------------------
def detect_header_row(raw: pd.DataFrame, max_scan: int = 30) -> int | None:
    """Kembalikan indeks (0-based) baris yang paling mirip header."""
    best_idx, best_score = None, 0
    for i in range(min(max_scan, len(raw))):
        names = {normalize_column_name(v) for v in raw.iloc[i].tolist()}
        score = len(names & KNOWN_COLUMNS)
        if score > best_score:
            best_idx, best_score = i, score
    return best_idx if best_score >= 4 else None


def list_sheets(path) -> list[str]:
    try:
        with pd.ExcelFile(path) as xls:  # tutup file agar bisa dihapus (Windows)
            return xls.sheet_names
    except Exception:
        return []


def _read_csv_ragged(path) -> pd.DataFrame:
    """Baca CSV yang boleh memiliki baris judul/kosong dengan jumlah kolom tidak sama."""
    with open(path, "rb") as f:
        raw = f.read()
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    lines = text.splitlines()
    # pilih pemisah yang paling banyak muncul pada baris terpanjang
    sample = max(lines[:50], key=len, default="")
    delim = max([",", ";", "\t", "|"], key=sample.count)
    rows = list(csv.reader(lines, delimiter=delim))
    width = max((len(r) for r in rows), default=0)
    rows = [[(v if v.strip() != "" else None) for v in r] + [None] * (width - len(r)) for r in rows]
    return pd.DataFrame(rows, dtype=object)


def read_raw(path, filename: str, sheet_name=None) -> pd.DataFrame:
    ext = filename.rsplit(".", 1)[-1].lower()
    if ext == "csv":
        return _read_csv_ragged(path)
    if ext == "xlsx":
        return pd.read_excel(path, sheet_name=sheet_name if sheet_name else 0,
                             header=None, dtype=object, engine="openpyxl")
    raise ValueError("Format file tidak didukung (gunakan .xlsx atau .csv)")


def read_dataset(path, filename: str, header_row: int | None = None, sheet_name=None):
    """Baca file dan kembalikan (DataFrame, nomor_baris_header_1based).

    header_row: nomor baris header (1-based). None -> deteksi otomatis.
    Kolom tambahan `_baris` menyimpan nomor baris asli di file.
    """
    raw = read_raw(path, filename, sheet_name)
    if raw.empty:
        raise ValueError("File kosong.")
    if header_row:
        idx = int(header_row) - 1
        if idx < 0 or idx >= len(raw):
            raise ValueError("Nomor baris header di luar jangkauan file.")
    else:
        idx = detect_header_row(raw)
        if idx is None:
            raise ValueError("Baris header tidak ditemukan. Isi opsi 'Header mulai dari baris'.")
    columns = [normalize_column_name(v) for v in raw.iloc[idx].tolist()]
    df = raw.iloc[idx + 1:].copy()
    df.columns = columns
    df = df.loc[:, [c for c in df.columns if c]]               # buang kolom tanpa nama
    df = df.loc[:, ~pd.Index(df.columns).duplicated()]
    df["_baris"] = df.index + 1                                 # nomor baris di Excel
    data_cols = [c for c in df.columns if c != "_baris"]
    df = df[~df[data_cols].apply(lambda r: all(_is_blank(v) for v in r), axis=1)]
    return df.reset_index(drop=True), idx + 1


def missing_columns(df: pd.DataFrame) -> list[str]:
    return [c for c in REQUIRED_IMPORT_COLUMNS if c not in df.columns]


# ---------------------------------------------------------------------------
# Validasi baris
# ---------------------------------------------------------------------------
def validate_feature_values(row: dict, errors: list[str]) -> dict:
    """Validasi 8 fitur model. Mengisi `errors` dan mengembalikan nilai bersih."""
    clean = {}
    for col, options in CATEGORICAL_FEATURES.items():
        val = row.get(col)
        if _is_blank(val):
            errors.append(f"{col} kosong")
            continue
        canon = canonical_category(val, options)
        if canon is None:
            errors.append(f"{col} '{val}' tidak valid (pilihan: {', '.join(options)})")
        else:
            clean[col] = canon
    for col, (lo, hi) in NUMERIC_FEATURES.items():
        val = row.get(col)
        if _is_blank(val):
            errors.append(f"{col} kosong")
            continue
        try:
            num = parse_number(val)
        except (ValueError, TypeError):
            errors.append(f"{col} '{val}' bukan angka")
            continue
        if not (lo <= num <= hi):
            errors.append(f"{col} {num:g} di luar rentang {lo:g}-{hi:g}")
        else:
            clean[col] = int(round(num)) if col == "volume_lalu_lintas" else round(num, 2)
    return clean


def validate_records(df: pd.DataFrame, existing_keys: set | None = None):
    """Validasi tiap baris hasil import.

    existing_keys: set (kode_ruas, 'YYYY-MM-DD', jenis_kerusakan) yang sudah ada di DB.
    Return (valid_rows, invalid_rows). invalid_rows berisi {'baris', 'kode_ruas', 'kesalahan'}.
    """
    existing_keys = existing_keys or set()
    seen: dict[tuple, int] = {}
    valid, invalid = [], []
    has_label = LABEL in df.columns

    for rec in df.to_dict(orient="records"):
        errors: list[str] = []
        baris = int(rec.get("_baris", 0))
        kode = "" if _is_blank(rec.get("kode_ruas")) else str(rec["kode_ruas"]).strip().upper()
        nama = "" if _is_blank(rec.get("nama_ruas")) else str(rec["nama_ruas"]).strip()

        if not kode:
            errors.append("kode_ruas kosong")
        elif not re.fullmatch(r"[A-Z0-9][A-Z0-9\-_.]{0,19}", kode):
            errors.append("kode_ruas hanya boleh huruf/angka/tanda hubung, maks 20 karakter")
        if not nama:
            errors.append("nama_ruas kosong")
        elif len(nama) > 150:
            errors.append("nama_ruas lebih dari 150 karakter")

        kec = canonical_category(rec.get("kecamatan"), KECAMATAN)
        if _is_blank(rec.get("kecamatan")):
            errors.append("kecamatan kosong")
        elif kec is None:
            errors.append(f"kecamatan '{rec.get('kecamatan')}' bukan kecamatan di Kota Padang")

        tgl = None
        try:
            tgl = parse_date(rec.get("tanggal_survei"))
            if not (date(2000, 1, 1) <= tgl <= date(2100, 12, 31)):
                errors.append("tanggal_survei di luar rentang wajar")
        except ValueError as e:
            errors.append(f"tanggal_survei {e}")

        clean = validate_feature_values(rec, errors)

        prioritas = None
        if has_label and not _is_blank(rec.get(LABEL)):
            prioritas = canonical_category(rec.get(LABEL), PRIORITAS)
            if prioritas is None:
                errors.append(f"prioritas '{rec.get(LABEL)}' tidak valid (Tinggi/Sedang/Rendah)")

        key = None
        if kode and tgl and "jenis_kerusakan" in clean:
            key = (kode, tgl.isoformat(), clean["jenis_kerusakan"])
            if key in seen:
                errors.append(f"duplikat dengan baris {seen[key]} di file")
            elif key in existing_keys:
                errors.append("duplikat: data survei yang sama sudah ada di database")

        if errors:
            invalid.append({"baris": baris, "kode_ruas": kode or "-", "kesalahan": errors})
        else:
            seen[key] = baris
            valid.append({
                "baris": baris, "kode_ruas": kode, "nama_ruas": nama, "kecamatan": kec,
                "tanggal_survei": tgl.isoformat(), **clean, "prioritas": prioritas,
            })
    return valid, invalid


def validate_input(data: dict):
    """Validasi input form prediksi. Return (clean_dict, list_error)."""
    errors: list[str] = []
    clean = validate_feature_values(data or {}, errors)
    return clean, errors


# ---------------------------------------------------------------------------
# Preprocessing untuk training
# ---------------------------------------------------------------------------
def clean_training_frame(df: pd.DataFrame):
    """Cek missing value, hapus baris tidak lengkap dan duplikat.

    Return (df_bersih, laporan_dict).
    """
    cols = FEATURES + [LABEL]
    lacking = [c for c in cols if c not in df.columns]
    if lacking:
        raise ValueError(f"Kolom wajib tidak ada: {', '.join(lacking)}")
    data = df[cols].copy()
    for c in NUMERIC_FEATURES:
        data[c] = pd.to_numeric(data[c], errors="coerce")
    for c, options in CATEGORICAL_FEATURES.items():
        data[c] = data[c].map(lambda v, o=options: canonical_category(v, o))
    data[LABEL] = data[LABEL].map(lambda v: canonical_category(v, PRIORITAS))

    report = {"jumlah_awal": int(len(data))}
    report["missing_per_kolom"] = {c: int(n) for c, n in data.isna().sum().items()}
    before = len(data)
    data = data.dropna()
    report["baris_missing_dihapus"] = int(before - len(data))
    before = len(data)
    data = data.drop_duplicates()
    report["duplikat_dihapus"] = int(before - len(data))
    report["jumlah_akhir"] = int(len(data))
    report["distribusi_kelas"] = {k: int(data[LABEL].eq(k).sum()) for k in PRIORITAS}
    return data.reset_index(drop=True), report


def build_encoder() -> OneHotEncoder:
    return OneHotEncoder(
        categories=[CATEGORICAL_FEATURES[c] for c in CATEGORICAL_FEATURES],
        handle_unknown="ignore",
        sparse_output=False,
    )


def transform_features(encoder: OneHotEncoder, df: pd.DataFrame) -> np.ndarray:
    """One-hot fitur kategorikal + fitur numerik apa adanya (untuk Gaussian NB)."""
    cat = encoder.transform(df[list(CATEGORICAL_FEATURES)].astype(str))
    num = df[list(NUMERIC_FEATURES)].astype(float).to_numpy()
    return np.hstack([cat, num])


def feature_names(encoder: OneHotEncoder) -> list[str]:
    return list(encoder.get_feature_names_out(list(CATEGORICAL_FEATURES))) + list(NUMERIC_FEATURES)

