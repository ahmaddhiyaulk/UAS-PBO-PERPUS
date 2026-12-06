from mysql.connector.errors import IntegrityError

from .database import Database, ModelError
from .utils import hari_ini, kode


class BukuModel:
    """CRUD buku (admin) + katalog dan pencarian (anggota)."""

    _SELECT = """
        SELECT b.id_buku,
               CONCAT('BK-', LPAD(b.id_buku, 3, '0')) AS kode_buku,
               b.judul, b.pengarang, b.penerbit, b.tahun_terbit,
               b.id_kategori, k.nama_kategori, b.stok, b.keterangan, b.tgl_ditambahkan
        FROM buku b
        JOIN kategori k ON k.id_kategori = b.id_kategori
    """

    @staticmethod
    def _filter(keyword, id_kategori, hanya_tersedia):
        where, params = [], []
        if keyword and keyword.strip():
            where.append("(b.judul LIKE %s OR b.pengarang LIKE %s)")
            params += [f"%{keyword.strip()}%"] * 2
        if id_kategori:
            where.append("b.id_kategori = %s")
            params.append(id_kategori)
        if hanya_tersedia:
            where.append("b.stok > 0")
        return (" WHERE " + " AND ".join(where)) if where else "", params

    @staticmethod
    def daftar(keyword="", id_kategori=None, hanya_tersedia=False, limit=None, offset=0):
        where, params = BukuModel._filter(keyword, id_kategori, hanya_tersedia)
        sql = BukuModel._SELECT + where + " ORDER BY b.id_buku"
        if limit:
            sql += " LIMIT %s OFFSET %s"
            params += [int(limit), int(offset)]
        return Database.query(sql, params)

    @staticmethod
    def hitung(keyword="", id_kategori=None, hanya_tersedia=False):
        where, params = BukuModel._filter(keyword, id_kategori, hanya_tersedia)
        return Database.one("SELECT COUNT(*) AS n FROM buku b" + where, params)["n"]

    @staticmethod
    def detail(id_buku):
        return Database.one(BukuModel._SELECT + " WHERE b.id_buku = %s", (id_buku,))

    @staticmethod
    def kode_berikutnya():
        row = Database.one("SELECT COALESCE(MAX(id_buku), 0) + 1 AS n FROM buku")
        return kode("BK", row["n"], 3)

    @staticmethod
    def _validasi(judul, pengarang, tahun, id_kategori, stok):
        judul, pengarang = (judul or "").strip(), (pengarang or "").strip()
        if not judul:
            raise ModelError("Judul buku wajib diisi.")
        if not pengarang:
            raise ModelError("Pengarang wajib diisi.")
        if not id_kategori:
            raise ModelError("Kategori wajib dipilih.")
        try:
            stok = int(stok)
        except (TypeError, ValueError):
            raise ModelError("Stok harus berupa angka.")
        if stok < 0:
            raise ModelError("Stok tidak boleh negatif.")
        if tahun in (None, "", 0):
            tahun = None
        else:
            try:
                tahun = int(tahun)
            except (TypeError, ValueError):
                raise ModelError("Tahun terbit harus berupa angka.")
            if not 1900 <= tahun <= hari_ini().year + 1:
                raise ModelError("Tahun terbit tidak valid.")
        return judul, pengarang, tahun, stok

    @staticmethod
    def tambah(judul, pengarang, penerbit, tahun, id_kategori, stok, keterangan=""):
        judul, pengarang, tahun, stok = BukuModel._validasi(judul, pengarang, tahun, id_kategori, stok)
        return Database.insert(
            "INSERT INTO buku (judul, pengarang, penerbit, tahun_terbit, id_kategori, stok, "
            "keterangan, tgl_ditambahkan) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
            (judul, pengarang, (penerbit or "").strip() or None, tahun, id_kategori, stok,
             (keterangan or "").strip() or None, hari_ini()),
        )

    @staticmethod
    def ubah(id_buku, judul, pengarang, penerbit, tahun, id_kategori, stok, keterangan=""):
        judul, pengarang, tahun, stok = BukuModel._validasi(judul, pengarang, tahun, id_kategori, stok)
        n = Database.execute(
            "UPDATE buku SET judul=%s, pengarang=%s, penerbit=%s, tahun_terbit=%s, "
            "id_kategori=%s, stok=%s, keterangan=%s WHERE id_buku=%s",
            (judul, pengarang, (penerbit or "").strip() or None, tahun, id_kategori, stok,
             (keterangan or "").strip() or None, id_buku),
        )
        # rowcount = 0 bisa berarti 'tidak ada perubahan', jadi cek keberadaan buku
        if n == 0 and BukuModel.detail(id_buku) is None:
            raise ModelError("Buku tidak ditemukan.")

    @staticmethod
    def hapus(id_buku):
        try:
            n = Database.execute("DELETE FROM buku WHERE id_buku = %s", (id_buku,))
        except IntegrityError as e:
            if e.errno == 1451:
                raise ModelError(
                    "Buku tidak dapat dihapus karena pernah diajukan atau dipinjam.\n"
                    "Ubah stok menjadi 0 jika buku tidak ingin dipinjam lagi."
                ) from e
            raise
        if n == 0:
            raise ModelError("Buku tidak ditemukan.")
