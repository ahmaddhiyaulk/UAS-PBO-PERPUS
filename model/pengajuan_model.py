from datetime import timedelta

from mysql.connector.errors import DatabaseError

from .database import Database, ModelError
from .pengaturan_model import PengaturanModel
from .utils import hari_ini, kode, sekarang


class PengajuanModel:
    """Pengajuan peminjaman: dibuat/diubah/dibatalkan anggota, disetujui/ditolak admin."""

    # ------------------------------------------------------------------ helper
    @staticmethod
    def _validasi_buku(daftar_id_buku, db=Database):
        ids = list(dict.fromkeys(int(i) for i in (daftar_id_buku or [])))  # buang duplikat
        if not ids:
            raise ModelError("Pilih minimal 1 buku.")
        maks = PengaturanModel.maks_buku(db)
        if len(ids) > maks:
            raise ModelError(f"Maksimal {maks} buku dalam satu pengajuan.")
        return ids

    @staticmethod
    def _cek_stok(tx, ids, kunci=False):
        """Pastikan semua buku ada dan stoknya masih tersedia."""
        marks = ",".join(["%s"] * len(ids))
        rows = tx.query(
            f"SELECT id_buku, judul, stok FROM buku WHERE id_buku IN ({marks})"
            + (" FOR UPDATE" if kunci else ""),
            ids,
        )
        if len(rows) != len(ids):
            raise ModelError("Ada buku yang tidak ditemukan di katalog.")
        for r in rows:
            if r["stok"] < 1:
                raise ModelError(f"Stok buku '{r['judul']}' sedang habis.")

    # ------------------------------------------------------------------ anggota
    @staticmethod
    def buat(nim, daftar_id_buku):
        ids = PengajuanModel._validasi_buku(daftar_id_buku)
        try:
            with Database.transaction() as tx:
                PengajuanModel._cek_stok(tx, ids)
                id_p = tx.insert(
                    "INSERT INTO pengajuan (nim, tgl_pengajuan) VALUES (%s, %s)", (nim, hari_ini())
                )
                for id_buku in ids:
                    tx.insert("INSERT INTO detail_pengajuan (id_pengajuan, id_buku) VALUES (%s, %s)",
                              (id_p, id_buku))
            return id_p
        except DatabaseError as e:
            if e.errno == 1644:      # pesan dari trigger maks. buku
                raise ModelError(e.msg) from e
            raise

    @staticmethod
    def ubah(id_pengajuan, nim, daftar_id_buku):
        """Ganti isi pengajuan. Hanya boleh selama status masih 'Menunggu'."""
        ids = PengajuanModel._validasi_buku(daftar_id_buku)
        try:
            with Database.transaction() as tx:
                p = tx.one("SELECT status FROM pengajuan WHERE id_pengajuan = %s AND nim = %s FOR UPDATE",
                           (id_pengajuan, nim))
                if p is None:
                    raise ModelError("Pengajuan tidak ditemukan.")
                if p["status"] != "Menunggu":
                    raise ModelError(f"Pengajuan sudah {p['status'].lower()} dan tidak bisa diubah.")
                PengajuanModel._cek_stok(tx, ids)
                tx.execute("DELETE FROM detail_pengajuan WHERE id_pengajuan = %s", (id_pengajuan,))
                for id_buku in ids:
                    tx.insert("INSERT INTO detail_pengajuan (id_pengajuan, id_buku) VALUES (%s, %s)",
                              (id_pengajuan, id_buku))
        except DatabaseError as e:
            if e.errno == 1644:
                raise ModelError(e.msg) from e
            raise

    @staticmethod
    def batalkan(id_pengajuan, nim):
        n = Database.execute(
            "UPDATE pengajuan SET status = 'Dibatalkan' "
            "WHERE id_pengajuan = %s AND nim = %s AND status = 'Menunggu'",
            (id_pengajuan, nim),
        )
        if n == 0:
            raise ModelError("Pengajuan tidak ditemukan atau sudah diproses admin, sehingga tidak bisa dibatalkan.")

    @staticmethod
    def daftar_anggota(nim, status=None):
        sql = """
            SELECT p.id_pengajuan, CONCAT('PGJ-', LPAD(p.id_pengajuan, 4, '0')) AS no_pengajuan,
                   p.tgl_pengajuan, p.status, p.catatan_admin, COUNT(dp.id_buku) AS jumlah_buku
            FROM pengajuan p
            LEFT JOIN detail_pengajuan dp ON dp.id_pengajuan = p.id_pengajuan
            WHERE p.nim = %s
        """
        params = [nim]
        if status:
            sql += " AND p.status = %s"
            params.append(status)
        sql += " GROUP BY p.id_pengajuan ORDER BY p.id_pengajuan DESC"
        return Database.query(sql, params)

    @staticmethod
    def isi(id_pengajuan):
        """Daftar buku di dalam satu pengajuan."""
        return Database.query(
            "SELECT b.id_buku, CONCAT('BK-', LPAD(b.id_buku, 3, '0')) AS kode_buku, b.judul, "
            "b.pengarang, k.nama_kategori, b.stok "
            "FROM detail_pengajuan dp JOIN buku b ON b.id_buku = dp.id_buku "
            "JOIN kategori k ON k.id_kategori = b.id_kategori "
            "WHERE dp.id_pengajuan = %s ORDER BY b.judul",
            (id_pengajuan,),
        )

    # ------------------------------------------------------------------ admin
    @staticmethod
    def daftar_admin(keyword="", status=None):
        sql = """
            SELECT p.id_pengajuan, CONCAT('PGJ-', LPAD(p.id_pengajuan, 4, '0')) AS no_pengajuan,
                   p.tgl_pengajuan, p.nim, a.nama_lengkap, p.status,
                   (SELECT GROUP_CONCAT(b.judul ORDER BY b.judul SEPARATOR ', ')
                      FROM detail_pengajuan dp JOIN buku b ON b.id_buku = dp.id_buku
                     WHERE dp.id_pengajuan = p.id_pengajuan) AS judul_buku,
                   (SELECT COUNT(*) FROM detail_pengajuan dp WHERE dp.id_pengajuan = p.id_pengajuan) AS jumlah_buku
            FROM pengajuan p
            JOIN anggota a ON a.nim = p.nim
            WHERE 1 = 1
        """
        params = []
        if keyword.strip():
            kw = f"%{keyword.strip()}%"
            sql += (" AND (a.nama_lengkap LIKE %s OR p.nim LIKE %s OR EXISTS ("
                    "SELECT 1 FROM detail_pengajuan x JOIN buku y ON y.id_buku = x.id_buku "
                    "WHERE x.id_pengajuan = p.id_pengajuan AND y.judul LIKE %s))")
            params += [kw, kw, kw]
        if status:
            sql += " AND p.status = %s"
            params.append(status)
        sql += " ORDER BY FIELD(p.status, 'Menunggu') DESC, p.id_pengajuan DESC"
        rows = Database.query(sql, params)
        lama = PengaturanModel.batas_hari()
        for r in rows:
            r["lama_hari"] = lama
        return rows

    @staticmethod
    def detail_admin(id_pengajuan):
        """Untuk panel Detail Pengajuan (stok tersedia, estimasi jatuh tempo, no. transaksi)."""
        p = Database.one(
            "SELECT p.id_pengajuan, CONCAT('PGJ-', LPAD(p.id_pengajuan, 4, '0')) AS no_pengajuan, "
            "p.tgl_pengajuan, p.nim, a.nama_lengkap, p.status, p.catatan_admin, t.id_transaksi "
            "FROM pengajuan p JOIN anggota a ON a.nim = p.nim "
            "LEFT JOIN transaksi t ON t.id_pengajuan = p.id_pengajuan WHERE p.id_pengajuan = %s",
            (id_pengajuan,),
        )
        if p is None:
            return None
        p["isi"] = PengajuanModel.isi(id_pengajuan)
        p["judul_buku"] = ", ".join(b["judul"] for b in p["isi"])
        p["stok_tersedia"] = min((b["stok"] for b in p["isi"]), default=0)
        p["no_transaksi"] = kode("TRX", p["id_transaksi"], 4) if p["id_transaksi"] else None
        p["estimasi_jatuh_tempo"] = hari_ini() + timedelta(days=PengaturanModel.batas_hari())
        return p

    @staticmethod
    def setujui(id_pengajuan, id_admin):
        """Setujui pengajuan: buat transaksi (nomor TRX otomatis) dan kurangi stok."""
        with Database.transaction() as tx:
            p = tx.one("SELECT nim, status FROM pengajuan WHERE id_pengajuan = %s FOR UPDATE", (id_pengajuan,))
            if p is None:
                raise ModelError("Pengajuan tidak ditemukan.")
            if p["status"] != "Menunggu":
                raise ModelError(f"Pengajuan ini sudah {p['status'].lower()}.")

            ids = [r["id_buku"] for r in tx.query(
                "SELECT id_buku FROM detail_pengajuan WHERE id_pengajuan = %s", (id_pengajuan,))]
            if not ids:
                raise ModelError("Pengajuan tidak berisi buku.")
            PengajuanModel._cek_stok(tx, ids, kunci=True)   # stok bisa berubah sejak diajukan

            tgl_pinjam = hari_ini()
            jatuh_tempo = tgl_pinjam + timedelta(days=PengaturanModel.batas_hari(tx))
            id_t = tx.insert(
                "INSERT INTO transaksi (id_pengajuan, nim, id_admin, tgl_pinjam, tgl_jatuh_tempo) "
                "VALUES (%s, %s, %s, %s, %s)",
                (id_pengajuan, p["nim"], id_admin, tgl_pinjam, jatuh_tempo),
            )
            for id_buku in ids:
                tx.insert("INSERT INTO detail_transaksi (id_transaksi, id_buku) VALUES (%s, %s)", (id_t, id_buku))
                tx.execute("UPDATE buku SET stok = stok - 1 WHERE id_buku = %s", (id_buku,))
            tx.execute(
                "UPDATE pengajuan SET status = 'Disetujui', id_admin = %s, tgl_diproses = %s "
                "WHERE id_pengajuan = %s",
                (id_admin, sekarang(), id_pengajuan),
            )
        return {"id_transaksi": id_t, "no_transaksi": kode("TRX", id_t, 4),
                "tgl_pinjam": tgl_pinjam, "tgl_jatuh_tempo": jatuh_tempo}

    @staticmethod
    def tolak(id_pengajuan, id_admin, alasan):
        alasan = (alasan or "").strip()
        if not alasan:
            raise ModelError("Alasan penolakan wajib diisi.")
        n = Database.execute(
            "UPDATE pengajuan SET status = 'Ditolak', catatan_admin = %s, id_admin = %s, tgl_diproses = %s "
            "WHERE id_pengajuan = %s AND status = 'Menunggu'",
            (alasan, id_admin, sekarang(), id_pengajuan),
        )
        if n == 0:
            raise ModelError("Pengajuan tidak ditemukan atau sudah diproses.")
