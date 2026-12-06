from .database import Database, ModelError
from .utils import format_rupiah, format_tanggal, hari_ini, hitung_terlambat, status_pinjam


class LaporanModel:
    """Laporan perpustakaan per periode (tanggal dari - sampai, inklusif)."""

    JENIS = ["Data Buku", "Data Anggota", "Peminjaman", "Pengembalian", "Denda"]

    @staticmethod
    def _cek_periode(dari, sampai):
        if dari > sampai:
            raise ModelError("Tanggal 'Dari' tidak boleh lebih besar dari tanggal 'Sampai'.")

    @staticmethod
    def ringkasan(dari, sampai):
        """5 kartu ringkasan pada tab Laporan."""
        LaporanModel._cek_periode(dari, sampai)
        p = (dari, sampai)
        satu = lambda sql, params=(): Database.one(sql, params)["n"]
        return {
            "total_buku": satu("SELECT COUNT(*) AS n FROM buku"),
            "buku_baru": satu("SELECT COUNT(*) AS n FROM buku WHERE tgl_ditambahkan BETWEEN %s AND %s", p),
            "total_anggota": satu("SELECT COUNT(*) AS n FROM anggota"),
            "anggota_baru": satu("SELECT COUNT(*) AS n FROM anggota WHERE tgl_daftar BETWEEN %s AND %s", p),
            "peminjaman": satu(
                "SELECT COUNT(*) AS n FROM detail_transaksi dt JOIN transaksi t ON t.id_transaksi = dt.id_transaksi "
                "WHERE t.tgl_pinjam BETWEEN %s AND %s", p),
            "pengembalian": satu(
                "SELECT COUNT(*) AS n FROM detail_transaksi WHERE tgl_kembali BETWEEN %s AND %s", p),
            "denda_terkumpul": int(satu(
                "SELECT COALESCE(SUM(jumlah_dibayar), 0) AS n FROM denda WHERE DATE(tgl_bayar) BETWEEN %s AND %s", p)),
        }

    @staticmethod
    def laporan(jenis, dari, sampai):
        """Mengembalikan {'kolom': [...], 'baris': [[...], ...]}; nilai sudah berupa teks siap tampil."""
        LaporanModel._cek_periode(dari, sampai)
        p = (dari, sampai)
        fn = {
            "Data Buku": LaporanModel._buku,
            "Data Anggota": LaporanModel._anggota,
            "Peminjaman": LaporanModel._peminjaman,
            "Pengembalian": LaporanModel._pengembalian,
            "Denda": LaporanModel._denda,
        }.get(jenis)
        if fn is None:
            raise ModelError("Jenis laporan tidak dikenal.")
        return fn(p)

    @staticmethod
    def _buku(p):
        rows = Database.query(
            "SELECT CONCAT('BK-', LPAD(b.id_buku, 3, '0')) AS kode, b.judul, b.pengarang, k.nama_kategori, "
            "b.tahun_terbit, b.stok, b.tgl_ditambahkan FROM buku b JOIN kategori k ON k.id_kategori = b.id_kategori "
            "WHERE b.tgl_ditambahkan BETWEEN %s AND %s ORDER BY b.id_buku", p)
        return {"kolom": ["Kode", "Judul Buku", "Pengarang", "Kategori", "Tahun", "Stok", "Ditambahkan"],
                "baris": [[r["kode"], r["judul"], r["pengarang"], r["nama_kategori"], r["tahun_terbit"] or "-",
                           r["stok"], format_tanggal(r["tgl_ditambahkan"])] for r in rows]}

    @staticmethod
    def _anggota(p):
        rows = Database.query(
            "SELECT a.nim, a.nama_lengkap, s.nama_prodi, a.no_hp, a.email, a.tgl_daftar FROM anggota a "
            "JOIN program_studi s ON s.id_prodi = a.id_prodi WHERE a.tgl_daftar BETWEEN %s AND %s "
            "ORDER BY a.tgl_daftar, a.nim", p)
        return {"kolom": ["NIM", "Nama Lengkap", "Program Studi", "No. HP", "Email", "Tgl Daftar"],
                "baris": [[r["nim"], r["nama_lengkap"], r["nama_prodi"], r["no_hp"] or "-", r["email"] or "-",
                           format_tanggal(r["tgl_daftar"])] for r in rows]}

    @staticmethod
    def _peminjaman(p):
        rows = Database.query(
            "SELECT CONCAT('TRX-', LPAD(t.id_transaksi, 4, '0')) AS no_trx, t.tgl_pinjam, t.tgl_jatuh_tempo, "
            "a.nama_lengkap, b.judul, dt.tgl_kembali FROM detail_transaksi dt "
            "JOIN transaksi t ON t.id_transaksi = dt.id_transaksi JOIN anggota a ON a.nim = t.nim "
            "JOIN buku b ON b.id_buku = dt.id_buku WHERE t.tgl_pinjam BETWEEN %s AND %s "
            "ORDER BY t.tgl_pinjam DESC, dt.id_detail DESC", p)
        return {"kolom": ["No. Transaksi", "Tanggal Pinjam", "Nama", "Judul Buku", "Tgl Kembali", "Status"],
                "baris": [[r["no_trx"], format_tanggal(r["tgl_pinjam"]), r["nama_lengkap"], r["judul"],
                           format_tanggal(r["tgl_kembali"]), status_pinjam(r["tgl_jatuh_tempo"], r["tgl_kembali"])]
                          for r in rows]}

    @staticmethod
    def _pengembalian(p):
        rows = Database.query(
            "SELECT CONCAT('TRX-', LPAD(t.id_transaksi, 4, '0')) AS no_trx, dt.tgl_kembali, t.tgl_jatuh_tempo, "
            "a.nama_lengkap, b.judul FROM detail_transaksi dt JOIN transaksi t ON t.id_transaksi = dt.id_transaksi "
            "JOIN anggota a ON a.nim = t.nim JOIN buku b ON b.id_buku = dt.id_buku "
            "WHERE dt.tgl_kembali BETWEEN %s AND %s ORDER BY dt.tgl_kembali DESC, dt.id_detail DESC", p)
        return {"kolom": ["No. Transaksi", "Tgl Kembali", "Nama", "Judul Buku", "Jatuh Tempo", "Terlambat"],
                "baris": [[r["no_trx"], format_tanggal(r["tgl_kembali"]), r["nama_lengkap"], r["judul"],
                           format_tanggal(r["tgl_jatuh_tempo"]),
                           f"{hitung_terlambat(r['tgl_jatuh_tempo'], r['tgl_kembali'])} hari"] for r in rows]}

    @staticmethod
    def _denda(p):
        rows = Database.query(
            "SELECT CONCAT('TRX-', LPAD(t.id_transaksi, 4, '0')) AS no_trx, a.nama_lengkap, b.judul, "
            "d.hari_terlambat, d.jumlah_denda, d.status_bayar, d.tgl_bayar FROM denda d "
            "JOIN detail_transaksi dt ON dt.id_detail = d.id_detail JOIN transaksi t ON t.id_transaksi = dt.id_transaksi "
            "JOIN anggota a ON a.nim = t.nim JOIN buku b ON b.id_buku = dt.id_buku "
            "WHERE dt.tgl_kembali BETWEEN %s AND %s ORDER BY dt.tgl_kembali DESC", p)
        return {"kolom": ["No. Transaksi", "Nama", "Judul Buku", "Terlambat", "Denda", "Status", "Tgl Bayar"],
                "baris": [[r["no_trx"], r["nama_lengkap"], r["judul"], f"{r['hari_terlambat']} hari",
                           format_rupiah(r["jumlah_denda"]), r["status_bayar"],
                           format_tanggal(r["tgl_bayar"].date()) if r["tgl_bayar"] else "-"] for r in rows]}
