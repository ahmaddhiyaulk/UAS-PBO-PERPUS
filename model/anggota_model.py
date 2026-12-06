from mysql.connector.errors import IntegrityError

from .database import Database, ModelError
from .utils import hari_ini, hash_password


class AnggotaModel:
    """Admin hanya boleh TAMBAH, LIHAT, dan CARI anggota.

    Sengaja tidak ada method ubah/hapus supaya aturan ini terjaga sampai ke lapisan data.
    """

    _SELECT = """
        SELECT a.nim, a.nama_lengkap, a.id_prodi, p.nama_prodi, a.no_hp, a.email, a.tgl_daftar
        FROM anggota a
        JOIN program_studi p ON p.id_prodi = a.id_prodi
    """

    @staticmethod
    def _filter(keyword, id_prodi):
        where, params = [], []
        if keyword and keyword.strip():
            where.append("(a.nama_lengkap LIKE %s OR a.nim LIKE %s)")
            params += [f"%{keyword.strip()}%"] * 2
        if id_prodi:
            where.append("a.id_prodi = %s")
            params.append(id_prodi)
        return (" WHERE " + " AND ".join(where)) if where else "", params

    @staticmethod
    def daftar(keyword="", id_prodi=None, limit=None, offset=0):
        where, params = AnggotaModel._filter(keyword, id_prodi)
        sql = AnggotaModel._SELECT + where + " ORDER BY a.tgl_daftar DESC, a.nim DESC"
        if limit:
            sql += " LIMIT %s OFFSET %s"
            params += [int(limit), int(offset)]
        return Database.query(sql, params)

    @staticmethod
    def hitung(keyword="", id_prodi=None):
        where, params = AnggotaModel._filter(keyword, id_prodi)
        return Database.one("SELECT COUNT(*) AS n FROM anggota a" + where, params)["n"]

    @staticmethod
    def detail(nim):
        return Database.one(AnggotaModel._SELECT + " WHERE a.nim = %s", (nim,))

    @staticmethod
    def daftar_prodi():
        """Untuk isi QComboBox program studi."""
        return Database.query("SELECT id_prodi, nama_prodi FROM program_studi ORDER BY nama_prodi")

    @staticmethod
    def tambah(nim, nama, id_prodi, no_hp, email, password):
        nim, nama = (nim or "").strip(), (nama or "").strip()
        if not nim.isdigit() or not 8 <= len(nim) <= 12:
            raise ModelError("NIM harus berupa angka 8 sampai 12 digit.")
        if not nama:
            raise ModelError("Nama lengkap wajib diisi.")
        if not id_prodi:
            raise ModelError("Program studi wajib dipilih.")
        if len(password or "") < 6:
            raise ModelError("Password minimal 6 karakter.")
        try:
            Database.insert(
                "INSERT INTO anggota (nim, nama_lengkap, id_prodi, no_hp, email, password_hash, tgl_daftar) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s)",
                (nim, nama, id_prodi, (no_hp or "").strip() or None, (email or "").strip() or None,
                 hash_password(password), hari_ini()),
            )
        except IntegrityError as e:
            if e.errno == 1062:
                raise ModelError(f"NIM {nim} sudah terdaftar.") from e
            raise
        return nim

    @staticmethod
    def statistik():
        """Untuk kartu di halaman Kelola Data Anggota."""
        t = hari_ini()
        return {
            "total": Database.one("SELECT COUNT(*) AS n FROM anggota")["n"],
            "baru_bulan_ini": Database.one(
                "SELECT COUNT(*) AS n FROM anggota WHERE YEAR(tgl_daftar) = %s AND MONTH(tgl_daftar) = %s",
                (t.year, t.month),
            )["n"],
            "sedang_meminjam": Database.one(
                "SELECT COUNT(DISTINCT t.nim) AS n FROM detail_transaksi dt "
                "JOIN transaksi t ON t.id_transaksi = dt.id_transaksi WHERE dt.tgl_kembali IS NULL"
            )["n"],
            "jumlah_prodi": Database.one("SELECT COUNT(*) AS n FROM program_studi")["n"],
        }
