"""Akses data tabel_user."""
import bcrypt

from .db import execute, fetch_all, fetch_one, insert, scalar

COLUMNS = "id_user, username, nama_lengkap, email, role, wajib_ganti_password, created_at, last_login"


def hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode("utf-8")


def check_password(plain: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
    except ValueError:
        return False


def get_by_username(username: str):
    return fetch_one("SELECT * FROM tabel_user WHERE LOWER(username) = LOWER(:u)", {"u": username})


def get(id_user: int):
    return fetch_one(f"SELECT {COLUMNS} FROM tabel_user WHERE id_user = :id", {"id": id_user})


def get_with_hash(id_user: int):
    return fetch_one("SELECT * FROM tabel_user WHERE id_user = :id", {"id": id_user})


def list_all():
    return fetch_all(f"SELECT {COLUMNS} FROM tabel_user ORDER BY role, username")


def username_exists(username: str, exclude_id: int | None = None) -> bool:
    return bool(scalar(
        "SELECT COUNT(*) FROM tabel_user WHERE LOWER(username) = LOWER(:u) AND id_user <> :x",
        {"u": username, "x": exclude_id or 0}))


def create(username, password, nama_lengkap, email, role, wajib_ganti=True):
    return insert(
        "INSERT INTO tabel_user (username, password_hash, nama_lengkap, email, role, wajib_ganti_password) "
        "VALUES (:u, :p, :n, :e, :r, :w)",
        {"u": username, "p": hash_password(password), "n": nama_lengkap, "e": email or None,
         "r": role, "w": 1 if wajib_ganti else 0}, "id_user")


def update(id_user, nama_lengkap, email, role):
    return execute(
        "UPDATE tabel_user SET nama_lengkap = :n, email = :e, role = :r WHERE id_user = :id",
        {"n": nama_lengkap, "e": email or None, "r": role, "id": id_user})


def set_password(id_user: int, password: str, wajib_ganti: bool = False):
    return execute(
        "UPDATE tabel_user SET password_hash = :p, wajib_ganti_password = :w WHERE id_user = :id",
        {"p": hash_password(password), "w": 1 if wajib_ganti else 0, "id": id_user})


def touch_login(id_user: int):
    execute("UPDATE tabel_user SET last_login = NOW() WHERE id_user = :id", {"id": id_user})


def delete(id_user: int):
    return execute("DELETE FROM tabel_user WHERE id_user = :id", {"id": id_user})


def count_admin() -> int:
    return int(scalar("SELECT COUNT(*) FROM tabel_user WHERE role = 'admin'") or 0)
