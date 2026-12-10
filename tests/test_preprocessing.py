"""Uji unit preprocessing & validasi data."""
import pandas as pd
import pytest

from ml.constants import FEATURES
from ml.preprocessing import (
    build_encoder, canonical_category, clean_training_frame, normalize_column_name, parse_date, parse_number,
    read_dataset, transform_features, validate_input, validate_records,
)


def test_normalisasi_nama_kolom():
    assert normalize_column_name("Persentase Kerusakan (%)") == "persentase_kerusakan"
    assert normalize_column_name("Volume Lalu Lintas (kend/hari)") == "volume_lalu_lintas"
    assert normalize_column_name(" Kode Ruas ") == "kode_ruas"


def test_kategori_tidak_peka_huruf():
    assert canonical_category("paving block", ["Aspal", "Paving Block"]) == "Paving Block"
    assert canonical_category("Tol", ["Arteri", "Lokal"]) is None


def test_parse_angka_dan_tanggal():
    assert parse_number("12,5") == 12.5
    assert parse_number("1.234,5") == 1234.5
    assert str(parse_date("28/01/2023")) == "2023-01-28"
    with pytest.raises(ValueError):
        parse_number("abc")


def test_deteksi_header_otomatis_baris_5(dataset_path):
    df, header = read_dataset(dataset_path, "dataset.xlsx")
    assert header == 5
    assert len(df) == 100
    for kol in ["kode_ruas", "tanggal_survei", "persentase_kerusakan", "prioritas"]:
        assert kol in df.columns


def test_header_manual(dataset_path):
    df, header = read_dataset(dataset_path, "dataset.xlsx", header_row=5)
    assert header == 5 and len(df) == 100


def test_dataset_valid_semua(valid_records):
    assert len(valid_records) == 100


def test_validasi_menolak_baris_salah():
    df = pd.DataFrame([
        {"_baris": 2, "kode_ruas": "RJ-1", "nama_ruas": "Jl. A", "kecamatan": "Pauh", "tanggal_survei": "2025-01-01",
         "jenis_permukaan": "Aspal", "fungsi_jalan": "Lokal", "jenis_kerusakan": "Retak", "tingkat_kerusakan": "Ringan",
         "riwayat_penanganan": "Rehabilitasi", "persentase_kerusakan": 10, "panjang_kerusakan": 20,
         "volume_lalu_lintas": 1000, "prioritas": "Rendah"},
        {"_baris": 3, "kode_ruas": "RJ-1", "nama_ruas": "Jl. A", "kecamatan": "Pauh", "tanggal_survei": "2025-01-01",
         "jenis_permukaan": "Aspal", "fungsi_jalan": "Lokal", "jenis_kerusakan": "Retak", "tingkat_kerusakan": "Ringan",
         "riwayat_penanganan": "Rehabilitasi", "persentase_kerusakan": 10, "panjang_kerusakan": 20,
         "volume_lalu_lintas": 1000, "prioritas": "Rendah"},                                   # duplikat
        {"_baris": 4, "kode_ruas": "", "nama_ruas": "Jl. B", "kecamatan": "Jakarta", "tanggal_survei": "x",
         "jenis_permukaan": "Tanah", "fungsi_jalan": "Lokal", "jenis_kerusakan": "Retak", "tingkat_kerusakan": "Ringan",
         "riwayat_penanganan": "Rehabilitasi", "persentase_kerusakan": 150, "panjang_kerusakan": 20,
         "volume_lalu_lintas": 1000, "prioritas": "Darurat"},
    ])
    valid, invalid = validate_records(df)
    assert len(valid) == 1
    assert invalid[0]["baris"] == 3 and "duplikat" in invalid[0]["kesalahan"][0]
    pesan = " ".join(invalid[1]["kesalahan"])
    for kata in ["kode_ruas kosong", "kecamatan", "tanggal_survei", "jenis_permukaan", "persentase_kerusakan", "prioritas"]:
        assert kata in pesan


def test_validasi_duplikat_database():
    df = pd.DataFrame([{"_baris": 2, "kode_ruas": "rj-1", "nama_ruas": "A", "kecamatan": "Pauh",
                        "tanggal_survei": "2025-01-01", "jenis_permukaan": "Aspal", "fungsi_jalan": "Lokal",
                        "jenis_kerusakan": "Retak", "tingkat_kerusakan": "Ringan", "riwayat_penanganan": "Rehabilitasi",
                        "persentase_kerusakan": 1, "panjang_kerusakan": 1, "volume_lalu_lintas": 1}])
    valid, invalid = validate_records(df, existing_keys={("RJ-1", "2025-01-01", "Retak")})
    assert not valid and "database" in invalid[0]["kesalahan"][0]


def test_clean_training_hapus_missing_dan_duplikat(valid_records):
    df = pd.DataFrame(valid_records[:20])
    df = pd.concat([df, df.iloc[[0]]], ignore_index=True)          # 1 duplikat
    df.loc[len(df)] = {**valid_records[1], "persentase_kerusakan": None}  # 1 missing
    bersih, laporan = clean_training_frame(df)
    assert laporan["jumlah_awal"] == 22
    assert laporan["baris_missing_dihapus"] == 1
    assert laporan["duplikat_dihapus"] == 1
    assert laporan["jumlah_akhir"] == 20 == len(bersih)


def test_one_hot_encoding_konsisten(contoh_input):
    enc = build_encoder().fit(pd.DataFrame([contoh_input])[FEATURES[:5]].astype(str))
    X = transform_features(enc, pd.DataFrame([contoh_input]))
    assert X.shape == (1, 3 + 4 + 5 + 3 + 4 + 3)   # 19 kolom one-hot + 3 numerik
    assert X[0, :19].sum() == 5                    # satu kolom aktif per atribut kategorikal
    assert list(X[0, -3:]) == [60, 300, 20000]


def test_validate_input_form(contoh_input):
    clean, err = validate_input(contoh_input)
    assert not err and clean["volume_lalu_lintas"] == 20000
    _, err = validate_input({**contoh_input, "persentase_kerusakan": -5, "fungsi_jalan": ""})
    assert len(err) == 2
