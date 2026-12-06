from model.connectiondb import get_connection


class Buku:
    def __init__(self):
        self.conn = get_connection()
        self.cursor = self.conn.cursor()

    def select_data_tabel(self):
        sql = "SELECT id_buku, judul, penulis, penerbit, tahun, kategori, stok FROM buku"
        self.cursor.execute(sql)
        return self.cursor.fetchall()

    def cari_buku(self, keyword):
        sql = """
            SELECT id_buku, judul, penulis, penerbit, tahun, kategori, stok
            FROM buku
            WHERE id_buku LIKE %s OR judul LIKE %s OR penulis LIKE %s OR kategori LIKE %s
        """
        like = f"%{keyword}%"
        self.cursor.execute(sql, (like, like, like, like))
        return self.cursor.fetchall()

    def insert_data(self, id_buku, judul, penulis, penerbit, tahun, kategori, stok):
        sql = """
            INSERT INTO buku (id_buku, judul, penulis, penerbit, tahun, kategori, stok)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        self.cursor.execute(sql, (id_buku, judul, penulis, penerbit, tahun, kategori, stok))
        self.conn.commit()

    def update_data(self, judul, penulis, penerbit, tahun, kategori, stok, id_buku):
        sql = """
            UPDATE buku
            SET judul = %s, penulis = %s, penerbit = %s, tahun = %s, kategori = %s, stok = %s
            WHERE id_buku = %s
        """
        self.cursor.execute(sql, (judul, penulis, penerbit, tahun, kategori, stok, id_buku))
        self.conn.commit()

    def delete_data(self, id_buku):
        sql = "DELETE FROM buku WHERE id_buku = %s"
        self.cursor.execute(sql, (id_buku,))
        self.conn.commit()
