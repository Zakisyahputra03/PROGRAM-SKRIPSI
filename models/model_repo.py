"""Akses data tabel_model + orkestrasi training."""
import json
import os

import pandas as pd
from flask import current_app
from sqlalchemy import text

from ml.predictor import cached_bundle, load_bundle, load_bundle_bytes
from ml.trainer import bundle_to_bytes, new_model_filename, train_naive_bayes

from . import file_repo, kerusakan_repo
from .db import execute, fetch_all, fetch_one, transaction


def list_all():
    return fetch_all(
        "SELECT m.*, u.nama_lengkap AS pembuat, "
        "(SELECT COUNT(*) FROM tabel_hasil_prediksi h WHERE h.id_model = m.id_model) AS jml_prediksi "
        "FROM tabel_model m LEFT JOIN tabel_user u ON u.id_user = m.id_user "
        "ORDER BY m.tanggal_training DESC, m.id_model DESC")


def get(id_model: int):
    row = fetch_one("SELECT * FROM tabel_model WHERE id_model = :id", {"id": id_model})
    return _decode(row)


def get_active():
    row = fetch_one("SELECT * FROM tabel_model WHERE status = 'aktif' ORDER BY id_model DESC LIMIT 1")
    return _decode(row)


def _decode(row):
    if row:
        row["confusion_matrix"] = json.loads(row["confusion_matrix"]) if row["confusion_matrix"] else None
        row["detail_training"] = json.loads(row["detail_training"]) if row.get("detail_training") else {}
    return row


def model_path(row) -> str:
    return os.path.join(current_app.config["MODEL_FOLDER"], os.path.basename(row["path_file_model"]))


def load_model_bundle(row):
    """Muat model dari tabel_file (database). Model lama yang masih berupa file di
    ml/saved_models/ tetap bisa dimuat dari disk."""
    nama = os.path.basename(row["path_file_model"])
    bundle = cached_bundle(nama)
    if bundle is not None:
        return bundle
    f = file_repo.get(nama)
    if f:
        return load_bundle_bytes(nama, f["isi"])
    return load_bundle(model_path(row))  # FileNotFoundError bila tidak ada di disk juga


def set_active(id_model: int):
    with transaction() as tx:
        tx.execute(text("UPDATE tabel_model SET status = 'arsip' WHERE status = 'aktif'"))
        tx.execute(text("UPDATE tabel_model SET status = 'aktif' WHERE id_model = :id"), {"id": id_model})


def train_and_store(rasio: str, nama: str, deskripsi: str, id_user, aktifkan: bool = True):
    rows = kerusakan_repo.training_rows()
    if not rows:
        raise ValueError("Belum ada data kerusakan berlabel untuk training.")
    bundle, hasil = train_naive_bayes(pd.DataFrame(rows), rasio=rasio)
    fname = new_model_filename()
    file_repo.put(fname, "model", "application/octet-stream", bundle_to_bytes(bundle))
    pk, mac = hasil["per_kelas"], hasil["macro"]
    detail = {k: hasil[k] for k in ("rasio", "random_state", "preprocessing", "prior",
                                    "jumlah_per_kelas_training", "parameter_gaussian",
                                    "per_kelas", "macro", "classification_report", "sampel_uji")}
    params = {
        "nama": nama, "desk": deskripsi or None, "rasio": rasio,
        "ntr": hasil["jumlah_training"], "nte": hasil["jumlah_testing"], "acc": hasil["accuracy"],
        "pt": pk["Tinggi"]["precision"], "rt": pk["Tinggi"]["recall"], "ft": pk["Tinggi"]["f1"],
        "ps": pk["Sedang"]["precision"], "rs": pk["Sedang"]["recall"], "fs": pk["Sedang"]["f1"],
        "pr": pk["Rendah"]["precision"], "rr": pk["Rendah"]["recall"], "fr": pk["Rendah"]["f1"],
        "pm": mac["precision"], "rm": mac["recall"], "fm": mac["f1"],
        "cm": json.dumps(hasil["confusion_matrix"]), "detail": json.dumps(detail, default=str),
        "path": fname, "u": id_user,
    }
    with transaction() as tx:
        if aktifkan:
            tx.execute(text("UPDATE tabel_model SET status = 'arsip' WHERE status = 'aktif'"))
        res = tx.execute(text(
            """INSERT INTO tabel_model (nama_model, deskripsi, rasio_split, jumlah_data_training,
               jumlah_data_testing, accuracy, precision_tinggi, recall_tinggi, f1_tinggi,
               precision_sedang, recall_sedang, f1_sedang, precision_rendah, recall_rendah, f1_rendah,
               precision_macro, recall_macro, f1_macro, confusion_matrix, detail_training,
               path_file_model, status, id_user)
               VALUES (:nama, :desk, :rasio, :ntr, :nte, :acc, :pt, :rt, :ft, :ps, :rs, :fs,
                       :pr, :rr, :fr, :pm, :rm, :fm, :cm, :detail, :path, :status, :u)"""),
            {**params, "status": "aktif" if aktifkan else "arsip"})
        id_model = res.lastrowid
    current_app.logger.info("Model #%s dilatih (rasio %s, akurasi %.4f)", id_model, rasio, hasil["accuracy"])
    return id_model, hasil


def update_info(id_model: int, nama: str, deskripsi: str):
    return execute("UPDATE tabel_model SET nama_model = :n, deskripsi = :d WHERE id_model = :id",
                   {"n": nama, "d": deskripsi or None, "id": id_model})
