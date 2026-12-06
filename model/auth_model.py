from .database import Database
from .utils import hash_password


class AuthModel:
    """Login admin (username) dan anggota (NIM)."""

    @staticmethod
    def login_admin(username, password):
        row = Database.one(
            "SELECT id_admin, username, nama_lengkap FROM admin "
            "WHERE username = %s AND password_hash = %s",
            (username.strip(), hash_password(password)),
        )
        return {**row, "role": "admin"} if row else None

    @staticmethod
    def login_anggota(nim, password):
        row = Database.one(
            "SELECT a.nim, a.nama_lengkap, p.nama_prodi FROM anggota a "
            "JOIN program_studi p ON p.id_prodi = a.id_prodi "
            "WHERE a.nim = %s AND a.password_hash = %s",
            (nim.strip(), hash_password(password)),
        )
        return {**row, "role": "anggota"} if row else None

    @staticmethod
    def login(username, password):
        """Coba sebagai admin dulu, lalu anggota. Hasil punya kunci 'role'. None jika gagal."""
        return AuthModel.login_admin(username, password) or AuthModel.login_anggota(username, password)
