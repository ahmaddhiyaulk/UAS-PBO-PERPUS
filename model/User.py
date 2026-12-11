import hashlib
from datetime import date
from model.connectiondb import BaseModel


def hash_password(password):
    return hashlib.sha256(str(password).encode("utf-8")).hexdigest()


class User(BaseModel):
    def login(self, username, password):
        pw_hash = hash_password(password)
        admin_sql = """
            SELECT id_admin
            FROM admin
            WHERE username = %s AND (password_hash = %s OR password_hash = %s)
            LIMIT 1
        """
        if self.fetch_one(admin_sql, (username, pw_hash, password)):
            return "admin"

        anggota_sql = """
            SELECT nim
            FROM anggota
            WHERE nim = %s AND (password_hash = %s OR password_hash = %s)
            LIMIT 1
        """
        if self.fetch_one(anggota_sql, (username, pw_hash, password)):
            return "anggota"

        return None

    def get_user_by_login(self, identifier):
        admin_row = self.fetch_one(
            "SELECT id_admin, username, nama_lengkap FROM admin WHERE username = %s LIMIT 1",
            (identifier,),
        )
        if admin_row:
            return {
                "id_admin": admin_row[0],
                "id_anggota": None,
                "username": admin_row[1],
                "nama": admin_row[2],
                "nim_nip": admin_row[1],
                "prodi": "Admin",
                "level": "Admin",
            }

        anggota_row = self.fetch_one(
            """
            SELECT a.nim, a.nama_lengkap, COALESCE(p.nama_prodi, '-'), a.no_hp, a.email
            FROM anggota a
            LEFT JOIN program_studi p ON a.id_prodi = p.id_prodi
            WHERE a.nim = %s
            LIMIT 1
            """,
            (identifier,),
        )
        if anggota_row:
            return {
                "id_admin": None,
                "id_anggota": anggota_row[0],
                "username": anggota_row[0],
                "nama": anggota_row[1],
                "nim_nip": anggota_row[0],
                "prodi": anggota_row[2],
                "no_hp": anggota_row[3] or "-",
                "email": anggota_row[4] or "-",
                "level": "Anggota",
            }
        return None

    def select_prodi(self):
        return self.fetch_all("SELECT id_prodi, nama_prodi FROM program_studi ORDER BY id_prodi ASC")

    def select_data_tabel(self):
        return self.select_anggota_lengkap()

    def select_anggota_lengkap(self):
        sql = """
            SELECT a.nim, a.nama_lengkap, COALESCE(p.nama_prodi, '-'), a.no_hp, a.email, a.tgl_daftar, a.id_prodi
            FROM anggota a
            LEFT JOIN program_studi p ON a.id_prodi = p.id_prodi
            ORDER BY a.tgl_daftar DESC, a.nim DESC
        """
        rows = self.fetch_all(sql)
        return [
            {
                "id_anggota": r[0],
                "nim_nip": r[0],
                "nama": r[1],
                "prodi": r[2],
                "no_hp": r[3] or "-",
                "email": r[4] or "-",
                "tgl_daftar": r[5],
                "id_prodi": r[6],
                "username": r[0],
                "level": "Anggota",
            }
            for r in rows
        ]

    def _resolve_prodi_id(self, prodi):
        if isinstance(prodi, int):
            return prodi
        row = self.fetch_one(
            "SELECT id_prodi FROM program_studi WHERE LOWER(nama_prodi) = LOWER(%s) LIMIT 1",
            (str(prodi).strip(),),
        )
        if row:
            return row[0]
        first = self.fetch_one("SELECT id_prodi FROM program_studi ORDER BY id_prodi ASC LIMIT 1")
        return first[0] if first else 1

    def insert_data(self, id_anggota, nama, nim_nip, prodi, username, password, level="Anggota", no_hp="", email="", tgl_daftar=None):
        nim = str(nim_nip or id_anggota or username).strip()
        id_prodi = self._resolve_prodi_id(prodi)
        pw_hash = hash_password(password)
        tgl = tgl_daftar or date.today().strftime("%Y-%m-%d")
        sql = """
            INSERT INTO anggota (nim, nama_lengkap, id_prodi, no_hp, email, password_hash, tgl_daftar)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        self.execute(sql, (nim, nama, id_prodi, no_hp or None, email or None, pw_hash, tgl))

    def delete_data(self, nim):
        self.execute("DELETE FROM anggota WHERE nim = %s", (nim,))
