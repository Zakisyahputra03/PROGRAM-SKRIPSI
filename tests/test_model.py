"""Uji unit training dan prediksi Gaussian Naive Bayes."""
import time

import pandas as pd
import pytest

from ml.constants import PRIORITAS
from ml.predictor import explain, load_bundle, predict_one, predict_records
from ml.trainer import save_bundle, train_naive_bayes


def test_split_stratified_80_20(trained):
    _, hasil = trained
    assert hasil["jumlah_training"] == 80 and hasil["jumlah_testing"] == 20
    assert set(hasil["prior"]) == set(PRIORITAS)
    assert sum(hasil["prior"].values()) == pytest.approx(1.0)


def test_split_70_30(valid_records):
    _, hasil = train_naive_bayes(pd.DataFrame(valid_records), rasio="70:30")
    assert hasil["jumlah_training"] == 70 and hasil["jumlah_testing"] == 30


def test_hasil_reproducible(valid_records):
    a = train_naive_bayes(pd.DataFrame(valid_records))[1]
    b = train_naive_bayes(pd.DataFrame(valid_records))[1]
    assert a["accuracy"] == b["accuracy"] and a["confusion_matrix"] == b["confusion_matrix"]


def test_metrik_evaluasi_lengkap(trained):
    _, hasil = trained
    cm = hasil["confusion_matrix"]["matrix"]
    assert len(cm) == 3 and sum(map(sum, cm)) == 20
    assert 0 <= hasil["accuracy"] <= 1
    assert hasil["accuracy"] >= 0.6          # model wajar pada dataset simulasi
    for k in PRIORITAS:
        assert {"precision", "recall", "f1", "support"} <= set(hasil["per_kelas"][k])


def test_rasio_tidak_valid(valid_records):
    with pytest.raises(ValueError):
        train_naive_bayes(pd.DataFrame(valid_records), rasio="50:50")


def test_data_terlalu_sedikit(valid_records):
    with pytest.raises(ValueError):
        train_naive_bayes(pd.DataFrame(valid_records[:5]))


def test_prediksi_probabilitas(trained, contoh_input):
    bundle, _ = trained
    h = predict_one(bundle, contoh_input)
    assert h["prioritas"] in PRIORITAS
    assert sum(h["probabilitas"].values()) == pytest.approx(1.0)
    assert h["prioritas"] == "Tinggi"          # kerusakan berat di jalan arteri ramai


def test_prediksi_kasus_ringan(trained):
    bundle, _ = trained
    h = predict_one(bundle, {"jenis_permukaan": "Paving Block", "fungsi_jalan": "Lingkungan",
                             "jenis_kerusakan": "Retak", "tingkat_kerusakan": "Ringan",
                             "riwayat_penanganan": "Pemeliharaan Rutin", "persentase_kerusakan": 5,
                             "panjang_kerusakan": 10, "volume_lalu_lintas": 300})
    assert h["prioritas"] == "Rendah"


def test_prediksi_cepat_di_bawah_3_detik(trained, valid_records):
    bundle, _ = trained
    t = time.perf_counter()
    predict_records(bundle, valid_records)
    assert time.perf_counter() - t < 3


def test_penjelasan_sama_dengan_sklearn(trained, contoh_input):
    bundle, _ = trained
    e = explain(bundle, contoh_input)
    assert e["selisih_sklearn"] < 1e-9
    assert e["prediksi"] == predict_one(bundle, contoh_input)["prioritas"]
    assert sum(e["posterior"].values()) == pytest.approx(1.0)
    assert len(e["per_atribut"]) == 8


def test_simpan_dan_muat_model(trained, tmp_path, contoh_input):
    bundle, _ = trained
    fname = save_bundle(bundle, str(tmp_path))
    loaded = load_bundle(str(tmp_path / fname))
    assert predict_one(loaded, contoh_input) == predict_one(bundle, contoh_input)
