from model.connectiondb import BaseModel


class Kategori(BaseModel):
    def select_data_tabel(self):
        sql = "SELECT id_kategori, nama_kategori, deskripsi FROM kategori ORDER BY id_kategori ASC"
        return self.fetch_all(sql)

    def select_with_counts(self):
        sql = """
            SELECT k.id_kategori, k.nama_kategori, k.deskripsi, COUNT(b.id_buku) AS jumlah_buku
            FROM kategori k
            LEFT JOIN buku b ON b.id_kategori = k.id_kategori
            GROUP BY k.id_kategori, k.nama_kategori, k.deskripsi
            ORDER BY k.id_kategori ASC
        """
        return self.fetch_all(sql)

    def insert_data(self, id_kategori, nama_kategori, deskripsi):
        raw_id = str(id_kategori or "").strip()
        digits = "".join(ch for ch in raw_id if ch.isdigit())
        if digits:
            sql = "INSERT INTO kategori (id_kategori, nama_kategori, deskripsi) VALUES (%s, %s, %s)"
            self.execute(sql, (int(digits), nama_kategori, deskripsi or None))
        else:
            sql = "INSERT INTO kategori (nama_kategori, deskripsi) VALUES (%s, %s)"
            self.execute(sql, (nama_kategori, deskripsi or None))

    def update_data(self, nama_kategori, deskripsi, id_kategori):
        sql = "UPDATE kategori SET nama_kategori = %s, deskripsi = %s WHERE id_kategori = %s"
        self.execute(sql, (nama_kategori, deskripsi or None, int(id_kategori)))

    def delete_data(self, id_kategori):
        sql = "DELETE FROM kategori WHERE id_kategori = %s"
        self.execute(sql, (int(id_kategori),))
