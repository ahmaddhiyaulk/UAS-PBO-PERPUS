from .database import Database
from .denda_model import DendaModel
from .transaksi_model import TransaksiModel
from .utils import hari_ini


class DashboardModel:
    @staticmethod
    def admin():
        """4 kartu + tabel aktivitas terkini di Dashboard Admin."""
        sedang_dipinjam = Database.one("SELECT COUNT(*) AS n FROM detail_transaksi WHERE tgl_kembali IS NULL")["n"]
        stok = Database.one("SELECT COALESCE(SUM(stok), 0) AS n FROM buku")["n"]
        return {
            "total_buku": int(stok) + sedang_dipinjam,          # semua eksemplar (di rak + sedang dipinjam)
            "total_judul": Database.one("SELECT COUNT(*) AS n FROM buku")["n"],
            "sedang_dipinjam": sedang_dipinjam,
            "total_anggota": Database.one("SELECT COUNT(*) AS n FROM anggota")["n"],
            "denda_hari_ini": DendaModel.ringkasan_admin()["terkumpul_hari_ini"],
            "aktivitas": TransaksiModel.terkini(8),
        }

    @staticmethod
    def anggota(nim):
        """4 kartu + tabel peminjaman aktif di Dashboard Anggota."""
        aktif = TransaksiModel.aktif_anggota(nim)
        belum_terlambat = [r for r in aktif if r["status"] == "Dipinjam"]    # jatuh tempo terdekat yg belum lewat
        terdekat = belum_terlambat[0] if belum_terlambat else None
        denda = DendaModel.ringkasan_anggota(nim)
        return {
            "sedang_dipinjam": len(aktif),
            "pengajuan_menunggu": Database.one(
                "SELECT COUNT(*) AS n FROM pengajuan WHERE nim = %s AND status = 'Menunggu'", (nim,))["n"],
            "jatuh_tempo_terdekat": terdekat["tgl_jatuh_tempo"] if terdekat else None,
            "judul_terdekat": terdekat["judul"] if terdekat else None,
            "denda_belum_dibayar": denda["belum_dibayar"],
            "buku_terlambat": denda["buku_terlambat"],
            "hari_terlambat_maks": denda["hari_terlambat_maks"],
            "aktif": aktif,
        }
