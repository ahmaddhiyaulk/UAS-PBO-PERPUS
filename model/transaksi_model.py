from .database import Database, ModelError
from .pengaturan_model import PengaturanModel
from .utils import hari_ini, hitung_terlambat, kode, status_pinjam


class TransaksiModel:
    """Peminjaman berjalan, pencatatan pengembalian, dan riwayat.

    Satu baris = satu buku (tabel detail_transaksi).
    Status 'Terlambat' dihitung di sini, bukan disimpan di database.
    """

    _SELECT = """
        SELECT dt.id_detail, t.id_transaksi,
               CONCAT('TRX-', LPAD(t.id_transaksi, 4, '0')) AS no_transaksi,
               t.nim, a.nama_lengkap, b.id_buku, b.judul, b.pengarang, k.nama_kategori,
               t.tgl_pinjam, t.tgl_jatuh_tempo, dt.tgl_kembali
        FROM detail_transaksi dt
        JOIN transaksi t ON t.id_transaksi = dt.id_transaksi
        JOIN anggota a   ON a.nim = t.nim
        JOIN buku b      ON b.id_buku = dt.id_buku
        JOIN kategori k  ON k.id_kategori = b.id_kategori
    """

    @staticmethod
    def _lengkapi(rows):
        """Tambahkan status, hari_terlambat, sisa_hari, dan denda_berjalan ke tiap baris."""
        tarif = PengaturanModel.tarif_denda()
        hari = hari_ini()
        for r in rows:
            r["status"] = status_pinjam(r["tgl_jatuh_tempo"], r["tgl_kembali"], hari)
            if r["tgl_kembali"] is None:
                r["hari_terlambat"] = hitung_terlambat(r["tgl_jatuh_tempo"], hari)
                r["sisa_hari"] = max(0, (r["tgl_jatuh_tempo"] - hari).days)
                r["denda_berjalan"] = r["hari_terlambat"] * tarif
            else:
                r["hari_terlambat"] = hitung_terlambat(r["tgl_jatuh_tempo"], r["tgl_kembali"])
                r["sisa_hari"] = 0
                r["denda_berjalan"] = 0
        return rows

    # ------------------------------------------------------------------ admin
    @staticmethod
    def dipinjam(keyword=""):
        """Buku yang belum dikembalikan (tab Pencatatan Pengembalian)."""
        sql = TransaksiModel._SELECT + " WHERE dt.tgl_kembali IS NULL"
        params = []
        if keyword.strip():
            kw = f"%{keyword.strip()}%"
            sql += (" AND (a.nama_lengkap LIKE %s OR t.nim LIKE %s OR b.judul LIKE %s "
                    "OR CONCAT('TRX-', LPAD(t.id_transaksi, 4, '0')) LIKE %s)")
            params += [kw] * 4
        sql += " ORDER BY t.tgl_jatuh_tempo, dt.id_detail"
        return TransaksiModel._lengkapi(Database.query(sql, params))

    @staticmethod
    def detail(id_detail):
        row = Database.one(TransaksiModel._SELECT + " WHERE dt.id_detail = %s", (id_detail,))
        return TransaksiModel._lengkapi([row])[0] if row else None

    @staticmethod
    def catat_pengembalian(id_detail, id_admin, tgl_kembali=None):
        """Catat pengembalian satu buku: isi tanggal kembali, TAMBAH stok, buat denda jika terlambat."""
        sekarang = hari_ini()
        tgl_kembali = tgl_kembali or sekarang
        with Database.transaction() as tx:
            d = tx.one(
                "SELECT dt.id_detail, dt.id_buku, dt.tgl_kembali, t.tgl_pinjam, t.tgl_jatuh_tempo "
                "FROM detail_transaksi dt JOIN transaksi t ON t.id_transaksi = dt.id_transaksi "
                "WHERE dt.id_detail = %s FOR UPDATE",
                (id_detail,),
            )
            if d is None:
                raise ModelError("Data peminjaman tidak ditemukan.")
            if d["tgl_kembali"] is not None:
                raise ModelError("Buku ini sudah tercatat dikembalikan.")
            if tgl_kembali < d["tgl_pinjam"]:
                raise ModelError("Tanggal kembali tidak boleh sebelum tanggal pinjam.")
            if tgl_kembali > sekarang:
                raise ModelError("Tanggal kembali tidak boleh melewati hari ini.")

            tx.execute("UPDATE detail_transaksi SET tgl_kembali = %s WHERE id_detail = %s", (tgl_kembali, id_detail))
            tx.execute("UPDATE buku SET stok = stok + 1 WHERE id_buku = %s", (d["id_buku"],))   # stok otomatis kembali

            hari = hitung_terlambat(d["tgl_jatuh_tempo"], tgl_kembali)
            id_denda, jumlah = None, 0
            if hari > 0:
                jumlah = hari * PengaturanModel.tarif_denda(tx)
                id_denda = tx.insert(
                    "INSERT INTO denda (id_detail, hari_terlambat, jumlah_denda) VALUES (%s, %s, %s)",
                    (id_detail, hari, jumlah),
                )
        info = TransaksiModel.detail(id_detail)
        return {"id_detail": id_detail, "no_transaksi": info["no_transaksi"], "judul": info["judul"],
                "tgl_kembali": tgl_kembali, "hari_terlambat": hari, "denda": jumlah, "id_denda": id_denda}

    @staticmethod
    def terkini(limit=8):
        """Aktivitas transaksi terkini untuk dashboard admin."""
        rows = Database.query(TransaksiModel._SELECT + " ORDER BY dt.id_detail DESC LIMIT %s", (int(limit),))
        rows = TransaksiModel._lengkapi(rows)
        for r in rows:
            r["tanggal"] = r["tgl_kembali"] or r["tgl_pinjam"]
        return rows

    @staticmethod
    def statistik_admin():
        """4 kartu di halaman Transaksi Pinjam & Kembali."""
        h = hari_ini()
        return {
            "pengajuan_menunggu": Database.one(
                "SELECT COUNT(*) AS n FROM pengajuan WHERE status = 'Menunggu'")["n"],
            "disetujui_hari_ini": Database.one(
                "SELECT COUNT(*) AS n FROM pengajuan WHERE status = 'Disetujui' AND DATE(tgl_diproses) = %s", (h,))["n"],
            "sedang_dipinjam": Database.one(
                "SELECT COUNT(*) AS n FROM detail_transaksi WHERE tgl_kembali IS NULL")["n"],
            "terlambat": Database.one(
                "SELECT COUNT(*) AS n FROM detail_transaksi dt JOIN transaksi t ON t.id_transaksi = dt.id_transaksi "
                "WHERE dt.tgl_kembali IS NULL AND t.tgl_jatuh_tempo < %s", (h,))["n"],
        }

    # ------------------------------------------------------------------ anggota
    @staticmethod
    def aktif_anggota(nim):
        """Peminjaman aktif milik anggota (dashboard & halaman Denda Saya)."""
        rows = Database.query(
            TransaksiModel._SELECT + " WHERE t.nim = %s AND dt.tgl_kembali IS NULL ORDER BY t.tgl_jatuh_tempo", (nim,))
        return TransaksiModel._lengkapi(rows)

    @staticmethod
    def riwayat_anggota(nim, keyword="", status=None):
        """Semua riwayat milik anggota. status: 'Dipinjam' | 'Dikembalikan' | 'Terlambat' | None."""
        sql = TransaksiModel._SELECT + " WHERE t.nim = %s"
        params = [nim]
        if keyword.strip():
            sql += " AND b.judul LIKE %s"
            params.append(f"%{keyword.strip()}%")
        sql += " ORDER BY t.tgl_pinjam DESC, dt.id_detail DESC"
        rows = TransaksiModel._lengkapi(Database.query(sql, params))
        if status:
            rows = [r for r in rows if r["status"] == status]
        # sertakan denda (jika ada) untuk panel detail
        denda = {d["id_detail"]: d for d in Database.query(
            "SELECT d.id_detail, d.jumlah_denda, d.status_bayar FROM denda d "
            "JOIN detail_transaksi dt ON dt.id_detail = d.id_detail "
            "JOIN transaksi t ON t.id_transaksi = dt.id_transaksi WHERE t.nim = %s", (nim,))}
        for r in rows:
            d = denda.get(r["id_detail"])
            r["denda"] = d["jumlah_denda"] if d else r["denda_berjalan"]
            r["status_bayar"] = d["status_bayar"] if d else ("Belum Dibayar" if r["denda_berjalan"] else None)
        return rows

    @staticmethod
    def ringkasan_riwayat(nim):
        rows = TransaksiModel.riwayat_anggota(nim)
        return {
            "total": len(rows),
            "sedang_dipinjam": sum(1 for r in rows if r["status"] in ("Dipinjam", "Terlambat")),
            "dikembalikan": sum(1 for r in rows if r["status"] == "Dikembalikan"),
            "terlambat": sum(1 for r in rows if r["status"] == "Terlambat"),
        }
