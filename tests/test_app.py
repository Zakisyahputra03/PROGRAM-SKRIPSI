"""Uji ringan aplikasi Flask yang tidak membutuhkan koneksi database."""
import pytest

from app import create_app


@pytest.fixture
def client():
    app = create_app({"TESTING": True})
    return app.test_client()


def test_halaman_login_tampil(client):
    r = client.get("/login")
    assert r.status_code == 200
    assert b"Dinas Pekerjaan Umum dan Penataan Ruang Kota Padang" in r.data
    assert b'name="csrf_token"' in r.data


def test_halaman_terlindungi_redirect_ke_login(client):
    for url in ["/dashboard", "/ruas/", "/kerusakan/", "/prediksi/", "/laporan/hasil"]:
        r = client.get(url)
        assert r.status_code == 302 and "/login" in r.location


def test_post_tanpa_csrf_ditolak(client):
    r = client.post("/login", data={"username": "admin", "password": "admin123"})
    assert r.status_code == 400


def test_api_prediksi_tanpa_login(client):
    r = client.post("/prediksi/proses", json={}, headers={"Accept": "application/json"})
    assert r.status_code in (400, 401)   # CSRF / belum login


def test_kelola_data_perlu_login(client):
    r = client.get("/pengaturan/data")
    assert r.status_code == 302 and "/login" in r.location


def test_hapus_semua_ditolak_untuk_non_admin(client):
    import time
    with client.session_transaction() as s:
        s.update(user_id=2, username="petugas", nama="Petugas", role="user", wajib_ganti=False, last_activity=time.time())
    client.application.config["WTF_CSRF_ENABLED"] = False
    assert client.get("/pengaturan/data").status_code == 403
    assert client.post("/pengaturan/data/hapus-semua", data={"konfirmasi": "HAPUS SEMUA"}).status_code == 403


def test_hapus_semua_tanpa_csrf_ditolak(client):
    r = client.post("/pengaturan/data/hapus-semua", data={"konfirmasi": "HAPUS SEMUA", "password": "x"})
    assert r.status_code == 400
