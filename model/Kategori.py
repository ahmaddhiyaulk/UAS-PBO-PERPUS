from model.connectiondb import get_connection


class Kategori:
    def __init__(self):
        self.conn = get_connection()
        self.cursor = self.conn.cursor()

    def select_data_tabel(self):
        sql = "SELECT id_kategori, nama_kategori, deskripsi FROM kategori"
        self.cursor.execute(sql)
        return self.cursor.fetchall()

    def insert_data(self, id_kategori, nama_kategori, deskripsi):
        sql = "INSERT INTO kategori (id_kategori, nama_kategori, deskripsi) VALUES (%s, %s, %s)"
        self.cursor.execute(sql, (id_kategori, nama_kategori, deskripsi))
        self.conn.commit()

    def update_data(self, nama_kategori, deskripsi, id_kategori):
        sql = "UPDATE kategori SET nama_kategori = %s, deskripsi = %s WHERE id_kategori = %s"
        self.cursor.execute(sql, (nama_kategori, deskripsi, id_kategori))
        self.conn.commit()

    def delete_data(self, id_kategori):
        sql = "DELETE FROM kategori WHERE id_kategori = %s"
        self.cursor.execute(sql, (id_kategori,))
        self.conn.commit()
