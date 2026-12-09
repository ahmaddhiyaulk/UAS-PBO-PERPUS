from model.connectiondb import BaseModel


class Transaksi(BaseModel):
    def get_pengaturan(self):
        defaults = {"batas_hari": 7, "maks_buku": 3, "tarif_denda": 2000}
        try:
            for k, v in self.fetch_all("SELECT kunci, nilai FROM pengaturan"):
                if k in defaults and str(v).isdigit():
                    defaults[k] = int(v)
        except Exception:
            pass
        # Pastikan tarif denda minimal Rp 2.000 per hari/buku sesuai ketentuan
        if defaults.get("tarif_denda", 0) != 2000:
            defaults["tarif_denda"] = 2000
        return defaults

    def count_buku_dipinjam(self, nim):
        row = self.fetch_one(
            """
            SELECT COUNT(*)
            FROM detail_transaksi dt
            JOIN transaksi t ON dt.id_transaksi = t.id_transaksi
            WHERE t.nim = %s AND dt.tgl_kembali IS NULL
            """,
            (str(nim).strip(),),
        )
        return int(row[0]) if row else 0

    def select_pengajuan(self, nim=None):
        where = "WHERE p.nim = %s" if nim else ""
        params = (nim,) if nim else ()
        sql = f"""
            SELECT p.id_pengajuan, p.nim, COALESCE(a.nama_lengkap, p.nim) AS nama_lengkap,
                   COALESCE(GROUP_CONCAT(b.judul ORDER BY b.id_buku SEPARATOR ', '), '-') AS daftar_judul,
                   p.tgl_pengajuan, p.status, p.catatan_admin,
                   COUNT(dp.id_buku) AS jml_buku
            FROM pengajuan p
            LEFT JOIN anggota a ON p.nim = a.nim
            LEFT JOIN detail_pengajuan dp ON p.id_pengajuan = dp.id_pengajuan
            LEFT JOIN buku b ON dp.id_buku = b.id_buku
            {where}
            GROUP BY p.id_pengajuan, p.nim, a.nama_lengkap, p.tgl_pengajuan, p.status, p.catatan_admin
            ORDER BY p.id_pengajuan DESC
        """
        return self.fetch_all(sql, params)

    def select_detail_transaksi(self, nim=None):
        where = "WHERE t.nim = %s" if nim else ""
        params = (nim,) if nim else ()
        sql = f"""
            SELECT dt.id_detail, t.id_transaksi, t.id_pengajuan,
                   t.nim, COALESCE(a.nama_lengkap, t.nim) AS nama_lengkap,
                   dt.id_buku, COALESCE(b.judul, '-') AS judul,
                   p.tgl_pengajuan, t.tgl_pinjam, t.tgl_jatuh_tempo, dt.tgl_kembali,
                   d.id_denda, COALESCE(d.hari_terlambat, 0) AS hari_terlambat,
                   COALESCE(d.jumlah_denda, 0) AS jumlah_denda,
                   d.status_bayar, COALESCE(d.jumlah_dibayar, 0) AS jumlah_dibayar, d.tgl_bayar
            FROM detail_transaksi dt
            JOIN transaksi t ON dt.id_transaksi = t.id_transaksi
            LEFT JOIN pengajuan p ON t.id_pengajuan = p.id_pengajuan
            LEFT JOIN anggota a ON t.nim = a.nim
            LEFT JOIN buku b ON dt.id_buku = b.id_buku
            LEFT JOIN denda d ON d.id_detail = dt.id_detail
            {where}
            ORDER BY t.id_transaksi DESC, dt.id_detail ASC
        """
        return self.fetch_all(sql, params)

    def select_denda(self, nim=None):
        where = "WHERE t.nim = %s" if nim else ""
        params = (nim,) if nim else ()
        sql = f"""
            SELECT d.id_denda, d.id_detail, t.id_transaksi, t.nim,
                   COALESCE(a.nama_lengkap, t.nim) AS nama_lengkap,
                   COALESCE(b.judul, '-') AS judul,
                   t.tgl_jatuh_tempo, dt.tgl_kembali,
                   d.hari_terlambat, d.jumlah_denda, d.status_bayar, d.jumlah_dibayar, d.tgl_bayar
            FROM denda d
            JOIN detail_transaksi dt ON d.id_detail = dt.id_detail
            JOIN transaksi t ON dt.id_transaksi = t.id_transaksi
            LEFT JOIN anggota a ON t.nim = a.nim
            LEFT JOIN buku b ON dt.id_buku = b.id_buku
            {where}
            ORDER BY d.id_denda DESC
        """
        return self.fetch_all(sql, params)

    def buat_pengajuan(self, nim, list_id_buku):
        cursor = self._ensure_cursor()
        cursor.execute(
            "INSERT INTO pengajuan (nim, tgl_pengajuan, status) VALUES (%s, CURDATE(), 'Menunggu')",
            (nim,),
        )
        id_pengajuan = cursor.lastrowid
        for id_buku in list_id_buku:
            cursor.execute(
                "INSERT INTO detail_pengajuan (id_pengajuan, id_buku) VALUES (%s, %s)",
                (id_pengajuan, int(id_buku)),
            )
        return id_pengajuan

    def ubah_pengajuan_buku(self, id_pengajuan, list_id_buku):
        cursor = self._ensure_cursor()
        cursor.execute("DELETE FROM detail_pengajuan WHERE id_pengajuan = %s", (int(id_pengajuan),))
        for id_buku in list_id_buku:
            cursor.execute(
                "INSERT INTO detail_pengajuan (id_pengajuan, id_buku) VALUES (%s, %s)",
                (int(id_pengajuan), int(id_buku)),
            )

    def setujui_pengajuan(self, id_pengajuan, id_admin=1):
        id_pengajuan = int(id_pengajuan)
        id_admin = int(id_admin or 1)
        pengaturan = self.get_pengaturan()
        batas_hari = pengaturan["batas_hari"]

        cursor = self._ensure_cursor()
        cursor.execute(
            "SELECT nim, status FROM pengajuan WHERE id_pengajuan = %s",
            (id_pengajuan,),
        )
        row = cursor.fetchone()
        if not row:
            raise ValueError("Pengajuan tidak ditemukan.")
        nim, status = row
        if status != "Menunggu":
            raise ValueError("Hanya pengajuan berstatus Menunggu yang dapat disetujui.")

        cursor.execute(
            "SELECT id_buku FROM detail_pengajuan WHERE id_pengajuan = %s",
            (id_pengajuan,),
        )
        buku_ids = [r[0] for r in cursor.fetchall()]

        maks_buku = pengaturan.get("maks_buku", 3)
        aktif_count = self.count_buku_dipinjam(nim)
        if aktif_count >= maks_buku:
            raise ValueError(
                f"Anggota ({nim}) sudah meminjam {aktif_count} buku (batas maksimal {maks_buku} buku) dan tidak dapat meminjam buku lagi."
            )
        if aktif_count + len(buku_ids) > maks_buku:
            sisa = max(0, maks_buku - aktif_count)
            raise ValueError(
                f"Anggota ({nim}) sedang meminjam {aktif_count} buku. Sisa kuota hanya {sisa} buku (maksimal {maks_buku} buku)."
            )

        cursor.execute(
            "UPDATE pengajuan SET status = 'Disetujui', id_admin = %s, tgl_diproses = NOW() WHERE id_pengajuan = %s",
            (id_admin, id_pengajuan),
        )
        cursor.execute(
            """
            INSERT INTO transaksi (id_pengajuan, nim, id_admin, tgl_pinjam, tgl_jatuh_tempo)
            VALUES (%s, %s, %s, CURDATE(), DATE_ADD(CURDATE(), INTERVAL %s DAY))
            """,
            (id_pengajuan, nim, id_admin, batas_hari),
        )
        id_transaksi = cursor.lastrowid
        for id_buku in buku_ids:
            cursor.execute(
                "INSERT INTO detail_transaksi (id_transaksi, id_buku, tgl_kembali) VALUES (%s, %s, NULL)",
                (id_transaksi, int(id_buku)),
            )
            cursor.execute(
                "UPDATE buku SET stok = GREATEST(0, stok - 1) WHERE id_buku = %s",
                (int(id_buku),),
            )
        return id_transaksi

    def ubah_status_pengajuan(self, id_pengajuan, status, id_admin=None, catatan=None):
        if id_admin is not None:
            sql = """
                UPDATE pengajuan
                SET status = %s, id_admin = %s, catatan_admin = %s, tgl_diproses = NOW()
                WHERE id_pengajuan = %s
            """
            self.execute(sql, (status, int(id_admin), catatan, int(id_pengajuan)))
        else:
            sql = "UPDATE pengajuan SET status = %s WHERE id_pengajuan = %s"
            self.execute(sql, (status, int(id_pengajuan)))

    def catat_pengembalian(self, id_detail, tgl_dikembalikan, hari_terlambat=0, jumlah_denda=0, id_admin=1):
        id_detail = int(id_detail)
        cursor = self._ensure_cursor()
        cursor.execute(
            "SELECT id_buku, tgl_kembali FROM detail_transaksi WHERE id_detail = %s",
            (id_detail,),
        )
        row = cursor.fetchone()
        if not row:
            raise ValueError("Detail transaksi tidak ditemukan.")
        id_buku, existing_tgl = row
        if existing_tgl is not None:
            raise ValueError("Buku ini sudah dicatat dikembalikan.")

        cursor.execute(
            "UPDATE detail_transaksi SET tgl_kembali = %s WHERE id_detail = %s",
            (tgl_dikembalikan, id_detail),
        )
        cursor.execute(
            "UPDATE buku SET stok = stok + 1 WHERE id_buku = %s",
            (int(id_buku),),
        )
        if int(jumlah_denda) > 0:
            cursor.execute(
                """
                INSERT INTO denda (id_detail, hari_terlambat, jumlah_denda, status_bayar, jumlah_dibayar, id_admin)
                VALUES (%s, %s, %s, 'Belum Dibayar', 0, %s)
                ON DUPLICATE KEY UPDATE
                    hari_terlambat = VALUES(hari_terlambat),
                    jumlah_denda = VALUES(jumlah_denda)
                """,
                (id_detail, int(hari_terlambat), int(jumlah_denda), int(id_admin or 1)),
            )

    def catat_pembayaran_denda(self, id_denda, jumlah_dibayar, tgl_bayar, id_admin=1):
        sql = """
            UPDATE denda
            SET status_bayar = 'Lunas',
                jumlah_dibayar = %s,
                tgl_bayar = %s,
                id_admin = %s
            WHERE id_denda = %s
        """
        self.execute(sql, (int(jumlah_dibayar), tgl_bayar, int(id_admin or 1), int(id_denda)))
