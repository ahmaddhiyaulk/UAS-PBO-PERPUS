from mysql.connector.errors import IntegrityError

from .database import Database, ModelError
from .utils import kode


class KategoriModel:
    _SELECT = """
        SELECT k.id_kategori,
               CONCAT('KT-', LPAD(k.id_kategori, 3, '0')) AS kode_kategori,
               k.nama_kategori, k.deskripsi,
               COUNT(b.id_buku) AS jumlah_buku
        FROM kategori k
        LEFT JOIN buku b ON b.id_kategori = k.id_kategori
    """

    @staticmethod
    def semua(keyword=""):
        sql = KategoriModel._SELECT
        params = []
        if keyword.strip():
            sql += " WHERE k.nama_kategori LIKE %s"
            params.append(f"%{keyword.strip()}%")
        sql += " GROUP BY k.id_kategori ORDER BY k.id_kategori"
        return Database.query(sql, params)

    @staticmethod
    def daftar_nama():
        """Untuk isi QComboBox: [{'id_kategori', 'nama_kategori'}, ...]"""
        return Database.query("SELECT id_kategori, nama_kategori FROM kategori ORDER BY nama_kategori")

    @staticmethod
    def detail(id_kategori):
        return Database.one(
            KategoriModel._SELECT + " WHERE k.id_kategori = %s GROUP BY k.id_kategori", (id_kategori,)
        )

    @staticmethod
    def kode_berikutnya():
        row = Database.one("SELECT COALESCE(MAX(id_kategori), 0) + 1 AS n FROM kategori")
        return kode("KT", row["n"], 3)

    @staticmethod
    def _validasi(nama):
        nama = (nama or "").strip()
        if not nama:
            raise ModelError("Nama kategori wajib diisi.")
        return nama

    @staticmethod
    def tambah(nama, deskripsi=""):
        nama = KategoriModel._validasi(nama)
        try:
            return Database.insert(
                "INSERT INTO kategori (nama_kategori, deskripsi) VALUES (%s, %s)",
                (nama, (deskripsi or "").strip() or None),
            )
        except IntegrityError as e:
            if e.errno == 1062:
                raise ModelError(f"Kategori '{nama}' sudah ada.") from e
            raise

    @staticmethod
    def ubah(id_kategori, nama, deskripsi=""):
        nama = KategoriModel._validasi(nama)
        try:
            Database.execute(
                "UPDATE kategori SET nama_kategori = %s, deskripsi = %s WHERE id_kategori = %s",
                (nama, (deskripsi or "").strip() or None, id_kategori),
            )
        except IntegrityError as e:
            if e.errno == 1062:
                raise ModelError(f"Kategori '{nama}' sudah ada.") from e
            raise

    @staticmethod
    def hapus(id_kategori):
        try:
            n = Database.execute("DELETE FROM kategori WHERE id_kategori = %s", (id_kategori,))
        except IntegrityError as e:
            if e.errno == 1451:
                raise ModelError("Kategori tidak dapat dihapus karena masih dipakai oleh buku.") from e
            raise
        if n == 0:
            raise ModelError("Kategori tidak ditemukan.")

    @staticmethod
    def statistik():
        """Untuk 3 kartu di halaman Kelola Kategori."""
        total = Database.one("SELECT COUNT(*) AS n FROM kategori")["n"]
        buku = Database.one("SELECT COUNT(*) AS n FROM buku")["n"]
        top = Database.one(
            "SELECT k.nama_kategori, COUNT(b.id_buku) AS jumlah FROM kategori k "
            "LEFT JOIN buku b ON b.id_kategori = k.id_kategori "
            "GROUP BY k.id_kategori ORDER BY jumlah DESC, k.nama_kategori LIMIT 1"
        )
        return {
            "total_kategori": total,
            "kategori_terbanyak": top["nama_kategori"] if top else "-",
            "jumlah_terbanyak": top["jumlah"] if top else 0,
            "total_buku": buku,
        }
