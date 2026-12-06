from .database import Database, ModelError
from .pengaturan_model import PengaturanModel
from .utils import hari_ini, sekarang


class DendaModel:
    """Denda keterlambatan.

    Ada dua jenis baris:
      * denda tercatat   : buku sudah dikembalikan terlambat (ada di tabel `denda`, id_denda terisi)
      * denda berjalan   : buku belum dikembalikan dan sudah lewat jatuh tempo
                           (dihitung langsung, id_denda = None, berjalan = True)
    Pembayaran hanya bisa dicatat untuk denda tercatat, jadi admin harus mencatat pengembalian dulu.
    """

    _KOLOM = """
        dt.id_detail, CONCAT('TRX-', LPAD(t.id_transaksi, 4, '0')) AS no_transaksi,
        t.nim, a.nama_lengkap, b.judul, t.tgl_jatuh_tempo, dt.tgl_kembali
    """
    _JOIN = """
        JOIN detail_transaksi dt ON dt.id_detail = {src}.id_detail
        JOIN transaksi t ON t.id_transaksi = dt.id_transaksi
        JOIN anggota a ON a.nim = t.nim
        JOIN buku b ON b.id_buku = dt.id_buku
    """

    @staticmethod
    def daftar(nim=None, keyword="", status_bayar=None):
        """status_bayar: 'Belum Dibayar' | 'Lunas' | None (semua)."""
        tarif, h = PengaturanModel.tarif_denda(), hari_ini()
        filt, p_filt = "", []
        if nim:
            filt += " AND t.nim = %s"
            p_filt.append(nim)
        if keyword.strip():
            kw = f"%{keyword.strip()}%"
            filt += (" AND (a.nama_lengkap LIKE %s OR b.judul LIKE %s "
                     "OR CONCAT('TRX-', LPAD(t.id_transaksi, 4, '0')) LIKE %s)")
            p_filt += [kw] * 3

        # 1) denda tercatat
        sql_a = (f"SELECT d.id_denda, {DendaModel._KOLOM}, d.hari_terlambat, d.jumlah_denda, "
                 f"d.jumlah_dibayar, d.status_bayar, 0 AS berjalan FROM denda d "
                 + DendaModel._JOIN.format(src="d") + " WHERE 1 = 1" + filt)
        p_a = list(p_filt)
        if status_bayar:
            sql_a += " AND d.status_bayar = %s"
            p_a.append(status_bayar)

        sql, params = sql_a, p_a
        # 2) denda berjalan (belum dikembalikan & terlambat) -> selalu 'Belum Dibayar'
        if status_bayar in (None, "Belum Dibayar"):
            sql_b = (f"SELECT NULL AS id_denda, {DendaModel._KOLOM}, "
                     f"DATEDIFF(%s, t.tgl_jatuh_tempo) AS hari_terlambat, "
                     f"DATEDIFF(%s, t.tgl_jatuh_tempo) * %s AS jumlah_denda, "
                     f"0 AS jumlah_dibayar, 'Belum Dibayar' AS status_bayar, 1 AS berjalan "
                     f"FROM detail_transaksi dt "
                     "JOIN transaksi t ON t.id_transaksi = dt.id_transaksi "
                     "JOIN anggota a ON a.nim = t.nim JOIN buku b ON b.id_buku = dt.id_buku "
                     "WHERE dt.tgl_kembali IS NULL AND t.tgl_jatuh_tempo < %s" + filt)
            sql = sql_a + " UNION ALL " + sql_b
            params = p_a + [h, h, tarif, h] + p_filt

        rows = Database.query(sql + " ORDER BY id_detail DESC", params)
        for r in rows:
            r["berjalan"] = bool(r["berjalan"])
        return rows

    @staticmethod
    def catat_pembayaran(id_denda, jumlah_dibayar, status_bayar, id_admin):
        """Perbarui status pembayaran: 'Lunas' atau 'Belum Dibayar' (boleh dicicil)."""
        if id_denda is None:
            raise ModelError("Buku ini belum dikembalikan.\nCatat pengembalian terlebih dahulu, baru bayar denda.")
        if status_bayar not in ("Lunas", "Belum Dibayar"):
            raise ModelError("Status pembayaran tidak valid.")
        try:
            jumlah_dibayar = int(jumlah_dibayar or 0)
        except (TypeError, ValueError):
            raise ModelError("Jumlah dibayar harus berupa angka.")
        if jumlah_dibayar < 0:
            raise ModelError("Jumlah dibayar tidak boleh negatif.")

        with Database.transaction() as tx:
            d = tx.one("SELECT jumlah_denda FROM denda WHERE id_denda = %s FOR UPDATE", (id_denda,))
            if d is None:
                raise ModelError("Data denda tidak ditemukan.")
            total = d["jumlah_denda"]
            if status_bayar == "Lunas":
                if jumlah_dibayar < total:
                    raise ModelError(f"Jumlah dibayar kurang dari total denda (Rp {total:,}).".replace(",", "."))
                jumlah_dibayar = total          # kelebihan uang = kembalian, tidak dicatat sebagai pendapatan
                tx.execute(
                    "UPDATE denda SET status_bayar='Lunas', jumlah_dibayar=%s, tgl_bayar=%s, id_admin=%s "
                    "WHERE id_denda=%s", (jumlah_dibayar, sekarang(), id_admin, id_denda))
            else:
                if jumlah_dibayar >= total:
                    raise ModelError("Jumlah dibayar sudah mencukupi, pilih status Lunas.")
                tx.execute(
                    "UPDATE denda SET status_bayar='Belum Dibayar', jumlah_dibayar=%s, "
                    "tgl_bayar=IF(%s > 0, %s, NULL), id_admin=%s WHERE id_denda=%s",
                    (jumlah_dibayar, jumlah_dibayar, sekarang(), id_admin, id_denda))

    @staticmethod
    def ringkasan_admin():
        rows = DendaModel.daftar()
        belum = [r for r in rows if r["status_bayar"] == "Belum Dibayar"]
        terkumpul = Database.one(
            "SELECT COALESCE(SUM(jumlah_dibayar), 0) AS n FROM denda WHERE DATE(tgl_bayar) = %s", (hari_ini(),))["n"]
        return {
            "belum_dibayar": int(sum(r["jumlah_denda"] - r["jumlah_dibayar"] for r in belum)),
            "transaksi_belum_lunas": len(belum),
            "terkumpul_hari_ini": int(terkumpul),
            "tarif": PengaturanModel.tarif_denda(),
            "batas_hari": PengaturanModel.batas_hari(),
        }

    @staticmethod
    def ringkasan_anggota(nim):
        rows = DendaModel.daftar(nim=nim)
        belum = [r for r in rows if r["status_bayar"] == "Belum Dibayar"]
        return {
            "belum_dibayar": int(sum(r["jumlah_denda"] - r["jumlah_dibayar"] for r in belum)),
            "lunas": int(sum(r["jumlah_dibayar"] for r in rows if r["status_bayar"] == "Lunas")),
            "buku_terlambat": sum(1 for r in rows if r["berjalan"]),
            "hari_terlambat_maks": max((r["hari_terlambat"] for r in rows if r["berjalan"]), default=0),
            "tarif": PengaturanModel.tarif_denda(),
            "batas_hari": PengaturanModel.batas_hari(),
        }
