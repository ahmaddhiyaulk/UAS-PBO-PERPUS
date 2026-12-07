from model.connectiondb import BaseModel


class Buku(BaseModel):
    def select_data_tabel(self):
        sql = """
            SELECT b.id_buku, b.judul, b.pengarang, b.penerbit, b.tahun_terbit,
                   COALESCE(k.nama_kategori, '-'), b.stok, b.id_kategori, b.keterangan, b.tgl_ditambahkan
            FROM buku b
            LEFT JOIN kategori k ON b.id_kategori = k.id_kategori
            ORDER BY b.id_buku ASC
        """
        return self.fetch_all(sql)

    def cari_buku(self, keyword):
        sql = """
            SELECT b.id_buku, b.judul, b.pengarang, b.penerbit, b.tahun_terbit,
                   COALESCE(k.nama_kategori, '-'), b.stok, b.id_kategori, b.keterangan, b.tgl_ditambahkan
            FROM buku b
            LEFT JOIN kategori k ON b.id_kategori = k.id_kategori
            WHERE CAST(b.id_buku AS CHAR) LIKE %s
               OR b.judul LIKE %s
               OR b.pengarang LIKE %s
               OR b.penerbit LIKE %s
               OR k.nama_kategori LIKE %s
            ORDER BY b.id_buku ASC
        """
        like = f"%{keyword}%"
        return self.fetch_all(sql, (like, like, like, like, like))

    def _resolve_kategori_id(self, kategori):
        if isinstance(kategori, int):
            return kategori
        row = self.fetch_one(
            "SELECT id_kategori FROM kategori WHERE LOWER(nama_kategori) = LOWER(%s) LIMIT 1",
            (str(kategori).strip(),),
        )
        if row:
            return row[0]
        first = self.fetch_one("SELECT id_kategori FROM kategori ORDER BY id_kategori ASC LIMIT 1")
        return first[0] if first else 1

    def insert_data(self, id_buku, judul, pengarang, penerbit, tahun_terbit, kategori, stok, keterangan=None):
        id_kategori = self._resolve_kategori_id(kategori)
        raw_id = str(id_buku or "").strip()
        digits = "".join(ch for ch in raw_id if ch.isdigit())
        tahun_val = int(tahun_terbit) if str(tahun_terbit).isdigit() else None
        if digits:
            sql = """
                INSERT INTO buku (id_buku, judul, pengarang, penerbit, tahun_terbit, id_kategori, stok, keterangan)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """
            self.execute(sql, (int(digits), judul, pengarang, penerbit or None, tahun_val, id_kategori, int(stok), keterangan))
        else:
            sql = """
                INSERT INTO buku (judul, pengarang, penerbit, tahun_terbit, id_kategori, stok, keterangan)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """
            self.execute(sql, (judul, pengarang, penerbit or None, tahun_val, id_kategori, int(stok), keterangan))

    def update_data(self, judul, pengarang, penerbit, tahun_terbit, kategori, stok, id_buku):
        id_kategori = self._resolve_kategori_id(kategori)
        tahun_val = int(tahun_terbit) if str(tahun_terbit).isdigit() else None
        sql = """
            UPDATE buku
            SET judul = %s, pengarang = %s, penerbit = %s, tahun_terbit = %s, id_kategori = %s, stok = %s
            WHERE id_buku = %s
        """
        self.execute(sql, (judul, pengarang, penerbit or None, tahun_val, id_kategori, int(stok), int(id_buku)))

    def adjust_stok(self, id_buku, delta):
        sql = "UPDATE buku SET stok = GREATEST(0, stok + %s) WHERE id_buku = %s"
        self.execute(sql, (int(delta), int(id_buku)))

    def delete_data(self, id_buku):
        sql = "DELETE FROM buku WHERE id_buku = %s"
        self.execute(sql, (int(id_buku),))
