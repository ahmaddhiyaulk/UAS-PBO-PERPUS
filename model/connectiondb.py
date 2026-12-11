import mysql.connector


def get_connection():
    return mysql.connector.connect(
        host="127.0.0.1",
        port=3306,
        user="root",
        password="120285",
        database="perpustakaan_polinema",
        autocommit=True,
    )


class BaseModel:
    """Base helper yang menjaga koneksi MySQL tetap aktif dan tidak crash saat inisialisasi."""

    def __init__(self):
        self.conn = None
        self.cursor = None

    def _ensure_cursor(self):
        if self.conn is None or not self.conn.is_connected():
            self.conn = get_connection()
        self.cursor = self.conn.cursor()
        return self.cursor

    def fetch_all(self, sql, params=()):
        cursor = self._ensure_cursor()
        cursor.execute(sql, params)
        return cursor.fetchall()

    def fetch_one(self, sql, params=()):
        cursor = self._ensure_cursor()
        cursor.execute(sql, params)
        return cursor.fetchone()

    def execute(self, sql, params=()):
        cursor = self._ensure_cursor()
        cursor.execute(sql, params)
        if not self.conn.autocommit:
            self.conn.commit()
        return cursor.rowcount
