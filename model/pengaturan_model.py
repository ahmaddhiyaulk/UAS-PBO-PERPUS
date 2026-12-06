from .database import Database, ModelError


class PengaturanModel:
    """Aturan perpustakaan yang tersimpan di tabel `pengaturan`."""

    @staticmethod
    def get_int(kunci, db=Database):
        row = db.one("SELECT nilai FROM pengaturan WHERE kunci = %s", (kunci,))
        if row is None:
            raise ModelError(f"Pengaturan '{kunci}' belum ada di database.")
        return int(row["nilai"])

    @staticmethod
    def maks_buku(db=Database):
        return PengaturanModel.get_int("maks_buku", db)

    @staticmethod
    def batas_hari(db=Database):
        return PengaturanModel.get_int("batas_hari", db)

    @staticmethod
    def tarif_denda(db=Database):
        return PengaturanModel.get_int("tarif_denda", db)
