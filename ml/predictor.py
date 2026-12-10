"""Prediksi dan penjelasan perhitungan Gaussian Naive Bayes."""
from __future__ import annotations

import io
import math
import os
import threading

import joblib
import numpy as np
import pandas as pd

from .constants import CATEGORICAL_FEATURES, FEATURES, NUMERIC_FEATURES, PRIORITAS
from .preprocessing import transform_features

_cache: dict[str, tuple[float, dict]] = {}
_lock = threading.Lock()


def load_bundle(path: str) -> dict:
    """Muat model .pkl dengan cache (dimuat ulang jika file berubah)."""
    if not os.path.exists(path):
        raise FileNotFoundError(f"File model tidak ditemukan: {os.path.basename(path)}")
    mtime = os.path.getmtime(path)
    with _lock:
        hit = _cache.get(path)
        if hit and hit[0] == mtime:
            return hit[1]
        bundle = joblib.load(path)
        _cache[path] = (mtime, bundle)
        return bundle


def cached_bundle(key: str) -> dict | None:
    """Bundle yang sudah pernah dimuat dari database (file model tidak pernah diubah setelah dibuat)."""
    with _lock:
        hit = _cache.get("db:" + key)
        return hit[1] if hit else None


def load_bundle_bytes(key: str, data: bytes) -> dict:
    """Muat bundle dari isi file .pkl yang disimpan di database, lalu simpan di cache."""
    bundle = joblib.load(io.BytesIO(data))
    with _lock:
        _cache["db:" + key] = (0.0, bundle)
    return bundle


def _to_frame(records: list[dict]) -> pd.DataFrame:
    return pd.DataFrame([{c: r[c] for c in FEATURES} for r in records])


def predict_records(bundle: dict, records: list[dict]) -> list[dict]:
    """Prediksi banyak data sekaligus. Setiap record berisi 8 fitur yang sudah tervalidasi."""
    if not records:
        return []
    model = bundle["model"]
    X = transform_features(bundle["encoder"], _to_frame(records))
    proba = model.predict_proba(X)
    classes = [str(c) for c in model.classes_]
    out = []
    for row in proba:
        p = {lab: float(row[classes.index(lab)]) if lab in classes else 0.0 for lab in PRIORITAS}
        best = max(PRIORITAS, key=lambda k: p[k])
        out.append({"prioritas": best, "probabilitas": p})
    return out


def predict_one(bundle: dict, record: dict) -> dict:
    return predict_records(bundle, [record])[0]


def _gauss_logpdf(x: float, mean: float, var: float) -> float:
    return -0.5 * math.log(2 * math.pi * var) - ((x - mean) ** 2) / (2 * var)


def explain(bundle: dict, record: dict) -> dict:
    """Rincian perhitungan: prior, likelihood tiap atribut, dan posterior tiap kelas.

    GaussianNB: P(C|X) ∝ P(C) · Π_j N(x_j; μ_Cj, σ²_Cj)
    Perhitungan dilakukan dalam bentuk logaritma agar tidak underflow.
    """
    model = bundle["model"]
    names = bundle["feature_names"]
    x = transform_features(bundle["encoder"], _to_frame([record]))[0]
    classes = [str(c) for c in model.classes_]
    order = [c for c in PRIORITAS if c in classes]
    idx = {c: classes.index(c) for c in order}

    prior = {c: float(model.class_prior_[idx[c]]) for c in order}
    log_joint = {c: math.log(prior[c]) for c in order}

    rows = []
    for j, name in enumerate(names):
        attr = next((a for a in CATEGORICAL_FEATURES if name.startswith(a + "_")), name)
        per_class = {}
        for c in order:
            k = idx[c]
            mean, var = float(model.theta_[k, j]), float(model.var_[k, j])
            lp = _gauss_logpdf(float(x[j]), mean, var)
            log_joint[c] += lp
            per_class[c] = {"mean": mean, "var": var, "log_likelihood": lp, "likelihood": math.exp(lp)}
        label = name[len(attr) + 1:] if attr != name else ""
        rows.append({"kolom": name, "atribut": attr, "nilai_kategori": label,
                     "x": float(x[j]), "per_kelas": per_class})

    # ringkasan per atribut asli (jumlah log-likelihood kolom one-hot milik atribut tsb.)
    per_atribut = []
    for attr in FEATURES:
        sub = [r for r in rows if r["atribut"] == attr]
        ll = {c: sum(r["per_kelas"][c]["log_likelihood"] for r in sub) for c in order}
        per_atribut.append({"atribut": attr, "nilai": record[attr], "log_likelihood": ll,
                            "likelihood": {c: math.exp(v) for c, v in ll.items()}})

    m = max(log_joint.values())
    denom = sum(math.exp(v - m) for v in log_joint.values())
    posterior = {c: math.exp(log_joint[c] - m) / denom for c in order}
    pred = max(order, key=lambda c: posterior[c])

    # sanity check terhadap predict_proba scikit-learn
    sk = model.predict_proba(x.reshape(1, -1))[0]
    selisih = max(abs(posterior[c] - float(sk[idx[c]])) for c in order)

    return {
        "kelas": order,
        "prior": prior,
        "kolom": rows,
        "per_atribut": per_atribut,
        "log_joint": log_joint,
        "posterior": posterior,
        "prediksi": pred,
        "selisih_sklearn": selisih,
        "numeric_features": list(NUMERIC_FEATURES),
        "var_smoothing": float(model.epsilon_),
        "x_vector": np.asarray(x).tolist(),
    }
