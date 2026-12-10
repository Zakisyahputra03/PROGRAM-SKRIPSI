import os
import sys

import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

DATASET = os.path.join(ROOT, "data", "Dataset_Prioritas_Jalan_PUPR_Padang.xlsx")


@pytest.fixture(scope="session")
def dataset_path():
    if not os.path.exists(DATASET):
        pytest.skip("File dataset tidak ditemukan di folder data/")
    return DATASET


@pytest.fixture(scope="session")
def valid_records(dataset_path):
    from ml.preprocessing import read_dataset, validate_records
    df, _ = read_dataset(dataset_path, "dataset.xlsx")
    valid, _ = validate_records(df)
    return valid


@pytest.fixture(scope="session")
def trained(valid_records):
    from ml.trainer import train_naive_bayes
    return train_naive_bayes(pd.DataFrame(valid_records), rasio="80:20")


@pytest.fixture
def contoh_input():
    return {
        "jenis_permukaan": "Aspal", "fungsi_jalan": "Arteri", "jenis_kerusakan": "Lubang",
        "tingkat_kerusakan": "Berat", "riwayat_penanganan": "Belum Pernah",
        "persentase_kerusakan": 60, "panjang_kerusakan": 300, "volume_lalu_lintas": 20000,
    }
