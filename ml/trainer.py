"""Training dan evaluasi model Gaussian Naive Bayes."""
from __future__ import annotations

import io
import os
from datetime import datetime

import joblib
import pandas as pd
import sklearn
from sklearn.metrics import (
    accuracy_score, classification_report, confusion_matrix,
    precision_recall_fscore_support,
)
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import GaussianNB

from .constants import CATEGORICAL_FEATURES, FEATURES, LABEL, NUMERIC_FEATURES, PRIORITAS, RANDOM_STATE
from .preprocessing import build_encoder, clean_training_frame, feature_names, transform_features

SPLIT_OPTIONS = {"80:20": 0.2, "70:30": 0.3}
MIN_DATA = 15


def train_naive_bayes(df: pd.DataFrame, rasio: str = "80:20", random_state: int = RANDOM_STATE):
    """Latih GaussianNB dan evaluasi pada data uji.

    Return (bundle, hasil) - bundle disimpan ke .pkl, hasil berisi metrik evaluasi.
    """
    if rasio not in SPLIT_OPTIONS:
        raise ValueError("Rasio pembagian harus 80:20 atau 70:30")
    data, prep = clean_training_frame(df)
    if len(data) < MIN_DATA:
        raise ValueError(f"Data berlabel terlalu sedikit ({len(data)}). Minimal {MIN_DATA} data.")
    counts = data[LABEL].value_counts()
    if len(counts) < len(PRIORITAS) or counts.min() < 2:
        raise ValueError("Setiap kelas (Tinggi, Sedang, Rendah) minimal harus memiliki 2 data.")

    X_df, y = data[FEATURES], data[LABEL]
    X_tr_df, X_te_df, y_tr, y_te = train_test_split(
        X_df, y, test_size=SPLIT_OPTIONS[rasio], stratify=y, random_state=random_state)

    encoder = build_encoder().fit(X_tr_df[list(CATEGORICAL_FEATURES)].astype(str))
    X_tr = transform_features(encoder, X_tr_df)
    X_te = transform_features(encoder, X_te_df)

    model = GaussianNB()
    model.fit(X_tr, y_tr)
    y_pred = model.predict(X_te)

    labels = PRIORITAS
    cm = confusion_matrix(y_te, y_pred, labels=labels)
    prec, rec, f1, sup = precision_recall_fscore_support(y_te, y_pred, labels=labels, zero_division=0)
    pm, rm, fm, _ = precision_recall_fscore_support(y_te, y_pred, labels=labels, average="macro", zero_division=0)

    per_kelas = {
        lab: {"precision": float(prec[i]), "recall": float(rec[i]), "f1": float(f1[i]), "support": int(sup[i])}
        for i, lab in enumerate(labels)
    }
    classes = list(model.classes_)
    names = feature_names(encoder)
    num_idx = [names.index(c) for c in NUMERIC_FEATURES]
    gauss = {
        cls: {names[j]: {"mean": float(model.theta_[k, j]), "var": float(model.var_[k, j])} for j in num_idx}
        for k, cls in enumerate(classes)
    }
    prior = {cls: float(model.class_prior_[k]) for k, cls in enumerate(classes)}
    count_train = {cls: int(model.class_count_[k]) for k, cls in enumerate(classes)}

    sampel_uji = []
    for (_, row), aktual, pred in zip(X_te_df.iterrows(), y_te, y_pred):
        sampel_uji.append({**{c: (row[c] if c in CATEGORICAL_FEATURES else float(row[c])) for c in FEATURES},
                           "aktual": aktual, "prediksi": pred})

    hasil = {
        "rasio": rasio,
        "random_state": random_state,
        "jumlah_training": int(len(y_tr)),
        "jumlah_testing": int(len(y_te)),
        "preprocessing": {**prep, "jumlah_kolom_onehot": len(names) - len(NUMERIC_FEATURES),
                          "fitur_hasil_encoding": names},
        "prior": {lab: prior.get(lab, 0.0) for lab in labels},
        "jumlah_per_kelas_training": {lab: count_train.get(lab, 0) for lab in labels},
        "parameter_gaussian": gauss,
        "accuracy": float(accuracy_score(y_te, y_pred)),
        "per_kelas": per_kelas,
        "macro": {"precision": float(pm), "recall": float(rm), "f1": float(fm)},
        "confusion_matrix": {"labels": labels, "matrix": cm.tolist()},
        "classification_report": classification_report(y_te, y_pred, labels=labels, digits=4, zero_division=0),
        "sampel_uji": sampel_uji,
    }
    bundle = {
        "model": model,
        "encoder": encoder,
        "features": FEATURES,
        "feature_names": names,
        "labels": labels,
        "trained_at": datetime.now().isoformat(timespec="seconds"),
        "sklearn_version": sklearn.__version__,
    }
    return bundle, hasil


def new_model_filename() -> str:
    return f"model_nb_{datetime.now():%Y%m%d_%H%M%S_%f}.pkl"


def bundle_to_bytes(bundle: dict) -> bytes:
    """Serialisasi bundle model (format joblib, sama dengan file .pkl) untuk disimpan di database."""
    buf = io.BytesIO()
    joblib.dump(bundle, buf)
    return buf.getvalue()


def save_bundle(bundle: dict, folder: str) -> str:
    os.makedirs(folder, exist_ok=True)
    fname = new_model_filename()
    path = os.path.join(folder, fname)
    joblib.dump(bundle, path)
    return fname

