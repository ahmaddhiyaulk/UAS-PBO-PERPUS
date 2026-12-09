from model.connectiondb import BaseModel


class Buku(BaseModel):
    _sampul_checked = False

    def _ensure_sampul_column(self):
        if Buku._sampul_checked:
            return
        try:
            row = self.fetch_one("SHOW COLUMNS FROM buku LIKE 'sampul'")
            if not row:
                self.execute("ALTER TABLE buku ADD COLUMN sampul VARCHAR(255) NULL AFTER keterangan")
            Buku._sampul_checked = True
        except Exception:
            pass

    def select_data_tabel(self):
        self._ensure_sampul_column()
        sql = """
            SELECT b.id_buku, b.judul, b.pengarang, b.penerbit, b.tahun_terbit,
                   COALESCE(k.nama_kategori, '-'), b.stok, b.id_kategori, b.keterangan, b.tgl_ditambahkan,
                   b.sampul
            FROM buku b
            LEFT JOIN kategori k ON b.id_kategori = k.id_kategori
            ORDER BY b.id_buku ASC
        """
        return self.fetch_all(sql)

    def cari_buku(self, keyword):
        self._ensure_sampul_column()
        sql = """
            SELECT b.id_buku, b.judul, b.pengarang, b.penerbit, b.tahun_terbit,
                   COALESCE(k.nama_kategori, '-'), b.stok, b.id_kategori, b.keterangan, b.tgl_ditambahkan,
                   b.sampul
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

    def insert_data(self, id_buku, judul, pengarang, penerbit, tahun_terbit, kategori, stok, keterangan=None, sampul=None):
        self._ensure_sampul_column()
        id_kategori = self._resolve_kategori_id(kategori)
        raw_id = str(id_buku or "").strip()
        digits = "".join(ch for ch in raw_id if ch.isdigit())
        tahun_val = int(tahun_terbit) if str(tahun_terbit).isdigit() else None
        if digits:
            sql = """
                INSERT INTO buku (id_buku, judul, pengarang, penerbit, tahun_terbit, id_kategori, stok, keterangan, sampul)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            self.execute(sql, (int(digits), judul, pengarang, penerbit or None, tahun_val, id_kategori, int(stok), keterangan, sampul or None))
        else:
            sql = """
                INSERT INTO buku (judul, pengarang, penerbit, tahun_terbit, id_kategori, stok, keterangan, sampul)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """
            self.execute(sql, (judul, pengarang, penerbit or None, tahun_val, id_kategori, int(stok), keterangan, sampul or None))

    def update_data(self, judul, pengarang, penerbit, tahun_terbit, kategori, stok, id_buku, sampul=None):
        self._ensure_sampul_column()
        id_kategori = self._resolve_kategori_id(kategori)
        tahun_val = int(tahun_terbit) if str(tahun_terbit).isdigit() else None
        sql = """
            UPDATE buku
            SET judul = %s, pengarang = %s, penerbit = %s, tahun_terbit = %s, id_kategori = %s, stok = %s, sampul = %s
            WHERE id_buku = %s
        """
        self.execute(sql, (judul, pengarang, penerbit or None, tahun_val, id_kategori, int(stok), sampul or None, int(id_buku)))

    def adjust_stok(self, id_buku, delta):
        sql = "UPDATE buku SET stok = GREATEST(0, stok + %s) WHERE id_buku = %s"
        self.execute(sql, (int(delta), int(id_buku)))

    def delete_data(self, id_buku):
        sql = "DELETE FROM buku WHERE id_buku = %s"
        self.execute(sql, (int(id_buku),))
